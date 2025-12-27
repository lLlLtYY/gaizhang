import streamlit as st
import boto3
from streamlit_calendar import calendar
import datetime

def page_cloud_gallery():
    st.header("💖 我们的恋爱时光轴")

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

    # --- 1. 初始化 Session State ---
    if "selected_date" not in st.session_state:
        st.session_state["selected_date"] = datetime.date.today().isoformat()

    # --- 2. 扫描已有日期的逻辑 ---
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

    # --- 3. 准备日历数据 ---
    calendar_events = []
    for date_str in active_dates:
        calendar_events.append({
            "title": "❤️",
            "start": date_str,
            "allDay": True,
            "backgroundColor": "#FF4B4B",
            "borderColor": "#FF4B4B"
        })

    calendar_options = {
        "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
        "initialView": "dayGridMonth",
        "contentHeight": "auto",
        "selectable": True,
    }

    # ==========================================
    # ✨ 交互区域：弹出式日历
    # ==========================================
    
    col1, col2 = st.columns([1, 3])
    
    with col1:
        with st.popover("📅 点击选择日期", use_container_width=True):
            st.markdown("### 请选择一天")
            
            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick'], key="calendar_widget")
            
            # --- 捕捉点击事件 (更稳健的修复版) ---
            new_date = None
            
            # A. 点击红心事件 (Event Click)
            if cal_data.get("eventClick"):
                event_info = cal_data["eventClick"]["event"]
                # 优先用 startStr，没有就用 start
                new_date = event_info.get("startStr") or event_info.get("start", "").split("T")[0]
            
            # B. 点击空白日期 (Date Click)
            elif cal_data.get("dateClick"):
                click_info = cal_data["dateClick"]
                # ⚠️ 这里的改动：先检查有没有 dateStr，如果没有，回退使用 date
                if "dateStr" in click_info:
                    new_date = click_info["dateStr"]
                else:
                    # 如果 dateStr 也不在，那我们就用 date 并截取由 T 分割的前半部分
                    # 这样做虽然可能有微小的时区风险，但至少不会报错 crash
                    raw_date = click_info.get("date", "")
                    new_date = raw_date.split("T")[0] if "T" in raw_date else raw_date

            # 如果选了新日期，更新状态并刷新页面
            if new_date and new_date != st.session_state["selected_date"]:
                st.session_state["selected_date"] = new_date
                st.rerun()

    with col2:
        st.info(f"当前浏览：**{st.session_state['selected_date']}**")

    # ==========================================
    # 4. 下方展示区域
    # ==========================================
    
    current_date = st.session_state["selected_date"]
    folder_prefix = f"{current_date}/"

    st.divider()

    # --- 上传区 ---
    with st.expander(f"➕ 上传照片到 {current_date}", expanded=False):
        uploaded_files = st.file_uploader("选择照片", type=["jpg", "png", "jpeg", "webp"], accept_multiple_files=True, key=f"up_{current_date}")
        if uploaded_files:
            if st.button("确认保存", type="primary"):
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
                    file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                    img_data = file_obj['Body'].read()
                    
                    st.image(img_data, use_container_width=True)
                    
                    with st.popover("操作"):
                        st.caption(display_name)
                        st.download_button("⬇️ 下载", img_data, file_name=display_name)
                        if st.button("🗑️ 删除", key=f"del_{file_key}"):
                            s3.delete_object(Bucket=bucket_name, Key=file_key)
                            st.rerun()
        else:
            st.markdown(f"""
            <div style="text-align: center; color: gray; padding: 20px;">
                <h4>📭 {current_date} 这一天是空白的</h4>
                <p>点击上方的 "➕ 上传照片" 留下回忆吧</p>
            </div>
            """, unsafe_allow_html=True)
            
    except Exception as e:
        st.error(f"读取云相册失败: {e}")
