import streamlit as st
import boto3
from streamlit_calendar import calendar
import datetime

def page_cloud_gallery():
    # --- 0. 基础配置 ---
    if "cloudflare" not in st.secrets:
        st.error("请配置 Secrets！")
        return

    bucket_name = st.secrets["cloudflare"]["bucket_name"]

    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
    s3 = get_s3_client()

    # --- 1. 状态管理 ---
    if "selected_date" not in st.session_state:
        st.session_state["selected_date"] = None

    # --- 2. CSS 深度美化 (Q弹交互版) ---
    st.markdown("""
        <style>
        /* 1. 调整日历整体容器：去除边框，增加圆角 */
        .fc { 
            border: none !important; 
            font-family: 'Arial', sans-serif;
            background: white;
        }
        
        /* 2. 标题和按钮颜色 */
        .fc-toolbar-title { font-size: 1.2em !important; color: #FF4B4B; font-weight: bold; }
        .fc-button { background-color: #FF9EAA !important; border: none !important; border-radius: 8px !important; }
        .fc-button:hover { background-color: #FF7084 !important; }
        
        /* 3. 日期格子交互 (关键！) */
        .fc-daygrid-day {
            transition: all 0.2s ease;
            cursor: pointer !important; /* 强制显示手型 */
        }
        /* 鼠标悬停在任意日期上，背景变浅粉色 */
        .fc-daygrid-day:hover {
            background-color: #FFF0F5 !important; 
        }
        /* 鼠标按下时的压感反馈 */
        .fc-daygrid-day:active {
            transform: scale(0.98);
            background-color: #FFE4E1 !important;
        }

        /* 4. 红心事件 (已有照片的日期) */
        .fc-event {
            background-color: #FF4B4B !important;
            border: none !important;
            box-shadow: 0 4px 6px rgba(255, 75, 75, 0.3);
            border-radius: 6px !important;
            text-align: center;
            cursor: pointer;
            transition: all 0.15s cubic-bezier(0.175, 0.885, 0.32, 1.275); /* 贝塞尔曲线让动画更Q弹 */
        }
        
        /* 悬停放大 */
        .fc-event:hover { 
            transform: scale(1.15) translateY(-2px); 
            box-shadow: 0 8px 15px rgba(255, 75, 75, 0.4);
            z-index: 100;
        }
        
        /* 点击时的按压回弹效果 */
        .fc-event:active {
            transform: scale(0.90);
            box-shadow: 0 2px 3px rgba(255, 75, 75, 0.3);
        }
        
        /* 今天的日期特别标识 */
        .fc-day-today { background: transparent !important; }
        .fc-day-today .fc-daygrid-day-number {
            background: #FF4B4B; color: white; border-radius: 50%; 
            width: 24px; height: 24px; display: flex; align-items: center; justify-content: center;
        }
        </style>
    """, unsafe_allow_html=True)

    # --- 3. 获取数据 ---
    def get_existing_dates():
        try:
            response = s3.list_objects_v2(Bucket=bucket_name, Delimiter='/')
            existing_dates = []
            if 'CommonPrefixes' in response:
                for prefix in response['CommonPrefixes']:
                    dir_name = prefix['Prefix'].strip('/') 
                    try:
                        datetime.date.fromisoformat(dir_name)
                        existing_dates.append(dir_name)
                    except ValueError:
                        continue
            return existing_dates
        except Exception:
            return []

    active_dates = get_existing_dates()

    # ==========================================
    # 🔘 核心交互区
    # ==========================================
    
    # 布局调整：给左侧按钮多一点空间 (从 [1,3] 改为 [1.5, 3])
    # 这样 Popover 弹出来的时候基础宽度会大一些
    col_ctrl, col_info = st.columns([1.5, 3])
    
    with col_ctrl:
        # Popover 容器
        with st.popover("📅 开启时光机 (点击选日期)", use_container_width=True):
            st.markdown("### 选择或创建回忆 ❤️")
            
            # --- 准备日历数据 ---
            calendar_events = []
            for date_str in active_dates:
                calendar_events.append({
                    "title": "❤️", # 图标
                    "start": date_str,
                    "allDay": True,
                    "display": "block", # 填满格子
                    "textColor": "white"
                })

            calendar_options = {
                "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
                "initialView": "dayGridMonth",
                
                # 🔥 关键修改：调整宽高比 🔥
                # 默认是 1.35，数值越大越扁。设为 1.8 或 2.0 可以解决“细长”问题
                "aspectRatio": 1.8, 
                
                "contentHeight": "auto",
                "selectable": True, 
                # 隐藏不必要的头部信息，让日历更简洁
                "dayHeaders": True,
                "fixedWeekCount": False, # 不显示多余的下个月的行
            }

            # --- 渲染日历 ---
            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick', 'eventClick'], key="popover_cal")
            
            # --- 交互逻辑 ---
            new_date = None
            
            # 1. 点击了红心
            if cal_data.get("eventClick"):
                event = cal_data["eventClick"]["event"]
                new_date = event.get("startStr") or event.get("start", "").split("T")[0]
            
            # 2. 点击了空白格子
            elif cal_data.get("dateClick"):
                info = cal_data["dateClick"]
                new_date = info.get("dateStr") or info.get("date", "").split("T")[0]

            # 3. 跳转
            if new_date and new_date != st.session_state["selected_date"]:
                st.session_state["selected_date"] = new_date
                st.rerun()

    # 右侧信息栏
    with col_info:
        if st.session_state["selected_date"]:
            st.markdown(f"### 🎞️ {st.session_state['selected_date']}")
        else:
            st.markdown("### 👈 点击左侧按钮")

    st.divider()

    # ==========================================
    # 📸 照片墙区域
    # ==========================================
    
    if st.session_state["selected_date"]:
        current_date = st.session_state["selected_date"]
        folder_prefix = f"{current_date}/"

        try:
            response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
            
            # 隐藏式上传栏
            with st.expander(f"➕ 添加照片到 {current_date}", expanded=False):
                uploaded_files = st.file_uploader("选择照片", type=["jpg", "png", "jpeg"], accept_multiple_files=True, key=f"up_{current_date}")
                if uploaded_files:
                    if st.button("上传", type="primary"):
                        bar = st.progress(0)
                        for i, f in enumerate(uploaded_files):
                            s3.upload_fileobj(f, bucket_name, f"{folder_prefix}{f.name}")
                            bar.progress((i+1)/len(uploaded_files))
                        st.success("上传完成")
                        st.rerun()

            # 展示逻辑
            if 'Contents' in response:
                files = response['Contents']
                files.sort(key=lambda x: x['LastModified'], reverse=True)
                
                cols = st.columns(3)
                for idx, obj in enumerate(files):
                    file_key = obj['Key']
                    with cols[idx % 3]:
                        file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                        img_data = file_obj['Body'].read()
                        
                        st.image(img_data, use_container_width=True)
                        
                        with st.popover("⚙️", help="管理"):
                            st.download_button("⬇️", img_data, file_name=file_key.split('/')[-1])
                            if st.button("🗑️", key=f"del_{file_key}"):
                                s3.delete_object(Bucket=bucket_name, Key=file_key)
                                st.rerun()
            else:
                st.info("👋 这一天还没有照片，快传一张吧！")

        except Exception as e:
            st.error(str(e))
            
    else:
        st.markdown("""
        <div style="text-align: center; color: #ccc; margin-top: 50px;">
            <h1>⏳</h1>
            <p>Select a date to travel back in time</p>
        </div>
        """, unsafe_allow_html=True)
