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

    # --- 2. CSS 美化 (保留之前的粉色恋爱风) ---
    st.markdown("""
        <style>
        /* 弹窗内的日历样式 */
        .fc { border: none !important; font-size: 0.9rem; }
        .fc-toolbar-title { font-size: 1.1em !important; color: #FF4B4B; }
        .fc-button { background-color: #FF9EAA !important; border: none !important; }
        
        /* 选中日期的红心样式 */
        .fc-event {
            background-color: #FF4B4B !important;
            border: none !important;
            box-shadow: 0 2px 5px rgba(255, 75, 75, 0.3);
            cursor: pointer;
            transition: transform 0.1s;
        }
        .fc-event:hover { transform: scale(1.1); } /* 鼠标悬停放大 */
        
        /* 今天的日期 */
        .fc-day-today { background: #FFF5F7 !important; }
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
    # 🔘 核心交互：只有一个按钮
    # ==========================================
    
    # 使用列布局把按钮居中或者放左边
    col_ctrl, col_info = st.columns([1, 3])
    
    with col_ctrl:
        # 这就是您要求的“小按钮”
        # 点击它，日历才会现身
        with st.popover("📅 开启时光机 (选日期)", use_container_width=True):
            st.markdown("### 请选择一天")
            
            # --- 准备日历数据 ---
            calendar_events = []
            for date_str in active_dates:
                calendar_events.append({
                    "title": "❤️",
                    "start": date_str,
                    "allDay": True,
                    "display": "block",
                    "textColor": "white"
                })

            calendar_options = {
                "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
                "initialView": "dayGridMonth",
                "contentHeight": "auto",
                "selectable": True, # 允许点击空白日期（开启新的一天）
            }

            # --- 渲染日历 ---
            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick', 'eventClick'], key="popover_cal")
            
            # --- 捕捉点击 (逻辑修复版) ---
            new_date = None
            
            # 1. 点了红心 (已有照片)
            if cal_data.get("eventClick"):
                event = cal_data["eventClick"]["event"]
                new_date = event.get("startStr") or event.get("start", "").split("T")[0]
            
            # 2. 点了空白格子 (新的一天)
            elif cal_data.get("dateClick"):
                info = cal_data["dateClick"]
                new_date = info.get("dateStr") or info.get("date", "").split("T")[0]

            # 3. 执行跳转
            if new_date and new_date != st.session_state["selected_date"]:
                st.session_state["selected_date"] = new_date
                st.rerun()

    # 右侧显示当前状态
    with col_info:
        if st.session_state["selected_date"]:
            st.markdown(f"### 🎞️ {st.session_state['selected_date']}")
        else:
            st.markdown("### 👈 点击左侧按钮开始回忆")

    st.divider()

    # ==========================================
    # 📸 下方：照片墙 (只展示，不干扰)
    # ==========================================
    
    if st.session_state["selected_date"]:
        current_date = st.session_state["selected_date"]
        folder_prefix = f"{current_date}/"

        try:
            response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
            
            # --- 上传工具 (折叠起来，保持干净) ---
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

            # --- 展示照片 ---
            if 'Contents' in response:
                files = response['Contents']
                files.sort(key=lambda x: x['LastModified'], reverse=True)
                
                # 瀑布流
                cols = st.columns(3)
                for idx, obj in enumerate(files):
                    file_key = obj['Key']
                    with cols[idx % 3]:
                        file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                        img_data = file_obj['Body'].read()
                        
                        st.image(img_data, use_container_width=True)
                        
                        # 极简操作栏
                        with st.popover("⚙️", help="下载或删除"):
                            st.download_button("⬇️ 下载", img_data, file_name=file_key.split('/')[-1])
                            if st.button("🗑️ 删除", key=f"del_{file_key}"):
                                s3.delete_object(Bucket=bucket_name, Key=file_key)
                                st.rerun()
            else:
                st.info("👋 这一天是新的开始，快传张照片吧！")

        except Exception as e:
            st.error(str(e))
            
    else:
        # 没选日期时的欢迎页
        st.markdown("""
        <div style="text-align: center; color: #aaa; margin-top: 50px;">
            <h1>⏳</h1>
            <p>时间停驻于此</p>
            <p>点击左上角日历，寻找那天的光影</p>
        </div>
        """, unsafe_allow_html=True)
