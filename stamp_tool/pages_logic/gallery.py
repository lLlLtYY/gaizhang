import streamlit as st
import boto3
from streamlit_calendar import calendar
import datetime

def page_cloud_gallery():
    # --- 0. 基础配置与连接 ---
    if "cloudflare" not in st.secrets:
        st.error("请先配置 Secrets (Cloudflare R2)！")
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

    # --- 1. 初始化状态 ---
    if "selected_date" not in st.session_state:
        st.session_state["selected_date"] = None # 默认不选中任何日期

    # --- 2. 扫描已有日期 ---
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

    # --- 3. 💅 CSS 注入：日历“整容”手术 ---
    # 这一段 CSS 负责让日历变美，增加点击反馈
    st.markdown("""
        <style>
        /* 隐藏日历自带的丑标题，我们用 Streamlit 的 */
        .fc-toolbar-title { font-size: 1.2rem !important; color: #555; font-family: sans-serif; }
        .fc-button { background-color: #FF9EAA !important; border: none !important; font-size: 0.8rem !important; }
        .fc-button:hover { background-color: #FF7084 !important; }
        
        /* 日历整体卡片风 */
        .fc { background: white; border-radius: 15px; padding: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); border: none !important; }
        .fc-scrollgrid { border: none !important; }
        .fc-col-header-cell { border: none !important; color: #888; font-weight: normal; padding-bottom: 10px !important;}
        .fc-daygrid-day { border: none !important; }
        
        /* 核心：让有事件的日期像个按钮 */
        .fc-event {
            cursor: pointer;
            border-radius: 8px !important;
            border: none !important;
            box-shadow: 0 2px 5px rgba(255, 75, 75, 0.3);
            transition: all 0.2s ease; /* 动画特效 */
        }
        /* 鼠标悬停特效：放大并加深阴影 */
        .fc-event:hover {
            transform: scale(1.1);
            box-shadow: 0 4px 10px rgba(255, 75, 75, 0.5);
            z-index: 100 !important;
        }
        
        /* 今天的日期高亮 */
        .fc-day-today { background: transparent !important; }
        .fc-day-today .fc-daygrid-day-number { 
            background: #f0f2f6; border-radius: 50%; width: 25px; height: 25px; 
            display: inline-flex; align-items: center; justify-content: center;
        }
        </style>
    """, unsafe_allow_html=True)

    st.header("💖 我们的恋爱日历")

    # ==========================================
    # ✨ 交互区域
    # ==========================================
    
    col1, col2 = st.columns([2, 1])

    with col1:
        # 准备日历数据
        calendar_events = []
        for date_str in active_dates:
            calendar_events.append({
                "title": "❤️", # 或者显示 "第N次"
                "start": date_str,
                "allDay": True,
                "backgroundColor": "#FF4B4B", # 恋爱红
                "borderColor": "#FF4B4B",
                "textColor": "white",
                "display": "block" # 让色块填满
            })

        calendar_options = {
            "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
            "initialView": "dayGridMonth",
            # 关键：高度自动，且不仅用点击空白
            "contentHeight": "auto", 
            "selectable": False, # 🚫 禁止点击空白日期
        }

        # 渲染日历 (注意 key 保持固定，防止闪烁)
        cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['eventClick'], key="love_calendar")
        
        # 捕捉点击
        if cal_data.get("eventClick"):
            event_info = cal_data["eventClick"]["event"]
            clicked_date = event_info.get("startStr") or event_info.get("start", "").split("T")[0]
            
            if clicked_date != st.session_state["selected_date"]:
                st.session_state["selected_date"] = clicked_date
                st.rerun()

    with col2:
        # 右侧侧边栏：操作区
        st.markdown("### 🌟 操作台")
        
        # 1. 记录新日子 (因为日历不能点空白了，所以这里必须有入口)
        with st.popover("➕ 记录新的一天", use_container_width=True):
            st.markdown("#### 选择一个日期")
            new_pick = st.date_input("日期", value=datetime.date.today())
            if st.button("确定创建", type="primary"):
                st.session_state["selected_date"] = new_pick.isoformat()
                st.rerun()

        st.divider()

        # 2. 当前状态
        if st.session_state["selected_date"]:
            st.markdown(f"👀 正在查看")
            st.markdown(f"## {st.session_state['selected_date']}")
            if st.button("🔙哪怕什么都不做，看看日历也开心"):
                st.session_state["selected_date"] = None
                st.rerun()
        else:
            st.info("👈 点击左侧日历上的 ❤️\n\n重温我们的美好回忆")

    # ==========================================
    # 👇 下方展示区域 (只有选中了日期才显示)
    # ==========================================
    
    if st.session_state["selected_date"]:
        current_date = st.session_state["selected_date"]
        folder_prefix = f"{current_date}/"

        st.divider()
        st.subheader(f"📸 {current_date} 的回忆相册")

        # --- 上传区 ---
        with st.expander("📤 上传照片", expanded=False):
            uploaded_files = st.file_uploader("添加照片", type=["jpg", "png", "jpeg", "webp"], accept_multiple_files=True, key=f"up_{current_date}")
            if uploaded_files:
                if st.button("开始上传", type="primary"):
                    progress_bar = st.progress(0)
                    for i, file in enumerate(uploaded_files):
                        file_path = f"{folder_prefix}{file.name}"
                        s3.upload_fileobj(file, bucket_name, file_path)
                        progress_bar.progress((i + 1) / len(uploaded_files))
                    st.success("上传成功！")
                    st.rerun()

        # --- 展示区 ---
        try:
            response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
            
            if 'Contents' in response:
                files = response['Contents']
                files.sort(key=lambda x: x['LastModified'], reverse=True)
                
                cols = st.columns(3)
                for idx, obj in enumerate(files):
                    file_key = obj['Key']
                    display_name = file_key.replace(folder_prefix, "")
                    
                    with cols[idx % 3]:
                        # 获取图片链接或数据
                        # 为了速度，这里依然读二进制，图片多可能会慢，生产环境建议生成签名URL
                        file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                        img_data = file_obj['Body'].read()
                        
                        st.image(img_data, use_container_width=True)
                        
                        # 下载/删除
                        with st.popover("⚙️"):
                            st.download_button("⬇️", img_data, file_name=display_name)
                            if st.button("🗑️", key=f"del_{file_key}"):
                                s3.delete_object(Bucket=bucket_name, Key=file_key)
                                st.rerun()
            else:
                st.warning("🧐 这个日期只有文件夹，没有照片？快传一张！")
                
        except Exception as e:
            st.error(f"读取失败: {e}")
