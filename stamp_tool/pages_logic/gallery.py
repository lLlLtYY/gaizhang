import streamlit as st
import boto3
from streamlit_calendar import calendar
import datetime

def page_cloud_gallery():
    # --- 0. 基础配置 ---
    if "cloudflare" not in st.secrets:
        st.error("❌ 请先配置 Secrets！")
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

    # --- 2. 核心修复：时区强力校正函数 ---
    def fix_timezone_bug(iso_timestamp):
        """
        输入: "2025-12-23T16:00:00.000Z" (UTC)
        输出: "2025-12-24" (北京时间)
        原理: 强制 +8 小时，修复日历组件少一天的 Bug
        """
        if not iso_timestamp:
            return None
        try:
            # 1. 解析 ISO 时间字符串
            # replace("Z", "+00:00") 是为了兼容 Python 的解析器
            dt_utc = datetime.datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
            
            # 2. 加上 8 小时 (北京时间 UTC+8)
            dt_local = dt_utc + datetime.timedelta(hours=8)
            
            # 3. 返回正确的日期字符串
            return dt_local.strftime("%Y-%m-%d")
        except Exception:
            # 如果解析失败，回退到简单截取（防止报错）
            return iso_timestamp.split("T")[0]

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
    
    col_ctrl, col_info = st.columns([1, 3])
    
    with col_ctrl:
        with st.popover("📅 开启时光机 (选日期)", use_container_width=True):
            st.markdown("### 选择一天 ❤️")
            
            # --- 准备日历数据 ---
            calendar_events = []
            for date_str in active_dates:
                calendar_events.append({
                    "title": "❤️", 
                    "start": date_str,
                    "allDay": True,
                    "backgroundColor": "#FF4B4B",
                    "borderColor": "#FF4B4B",
                    "display": "block",
                    "textColor": "white"
                })

            calendar_options = {
                "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
                "initialView": "dayGridMonth",
                # 保持 1.8 比例，防止细长
                "aspectRatio": 1.8,
                "contentHeight": "auto",
                "selectable": True,
            }

            # --- 渲染日历 ---
            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick', 'eventClick'], key="popover_cal")
            
            new_date = None
            
            # 🔥🔥🔥 修复逻辑应用点 🔥🔥🔥
            
            # 情况A: 点击了红心 (Event)
            if cal_data.get("eventClick"):
                e = cal_data["eventClick"]["event"]
                # Event 通常 startStr 是准的，如果不行就用 start 走校正
                raw_date = e.get("startStr") or e.get("start")
                # 如果是 ISO 格式 (带T)，就走校正
                if "T" in str(raw_date):
                    new_date = fix_timezone_bug(raw_date)
                else:
                    new_date = raw_date
            
            # 情况B: 点击了空白格子 (Date)
            elif cal_data.get("dateClick"):
                d = cal_data["dateClick"]
                # 优先找 dateStr (虽然你说没有)，没有就找 date 并校正
                raw_date = d.get("dateStr") or d.get("date")
                
                if "T" in str(raw_date):
                    # 只要看见 T，说明是 UTC 时间，必须 +8 小时
                    new_date = fix_timezone_bug(raw_date)
                else:
                    new_date = raw_date

            # 执行跳转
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
            
            # 上传栏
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
                        
                        with st.popover("⚙️"):
                            st.download_button("⬇️", img_data, file_name=file_key.split('/')[-1])
                            if st.button("🗑️", key=f"del_{file_key}"):
                                s3.delete_object(Bucket=bucket_name, Key=file_key)
                                st.rerun()
            else:
                st.info("👋 这一天是新的开始，快传张照片吧！")

        except Exception as e:
            st.error(str(e))
            
    else:
        st.markdown("""
        <div style="text-align: center; color: #ccc; margin-top: 50px;">
            <h1>⏳</h1>
            <p>点击上方按钮，回到那一天</p>
        </div>
        """, unsafe_allow_html=True)
