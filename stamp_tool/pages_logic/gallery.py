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

    # --- 2. 获取数据 ---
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
        # 这里的 popover 会生成一个按钮
        with st.popover("📅 开启时光机 (选日期)", use_container_width=True):
            st.markdown("### 选择一天 ❤️")
            
            # --- 准备日历数据 (使用内置颜色美化) ---
            calendar_events = []
            for date_str in active_dates:
                calendar_events.append({
                    "title": "❤️",  # 直接显示心形
                    "start": date_str,
                    "allDay": True,
                    "color": "#FF4B4B", # 强制设定红色背景
                    "textColor": "white",
                    "display": "block" 
                })

            calendar_options = {
                "headerToolbar": {"left": "title", "center": "", "right": "prev,next"},
                "initialView": "dayGridMonth",
                "aspectRatio": 1.5, # 宽高比：让日历扁一点，好看点
                "selectable": True, # 允许点击
                # 🔥【关键修复1】强制使用本地时区，拒绝UTC转换 🔥
                "timeZone": "local", 
            }

            # --- 渲染日历 ---
            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick', 'eventClick'], key="popover_cal")
            
            # --- 交互逻辑 (调试用) ---
            # 如果需要看原始数据，可以把下面这行取消注释
            # st.write(cal_data) 

            new_date = None
            
            # 🔥【关键修复2】只读取 String 字段，绝对精准 🔥
            
            # 情况A: 点击了红心 (Event)
            if cal_data.get("eventClick"):
                e = cal_data["eventClick"]["event"]
                # 优先拿 startStr (它是单纯的字符串 '2023-12-25')
                # 绝对不要用 start (它是时间戳，会导致时区问题)
                new_date = e.get("startStr")
            
            # 情况B: 点击了空白格子 (Date)
            elif cal_data.get("dateClick"):
                d = cal_data["dateClick"]
                # 优先拿 dateStr
                new_date = d.get("dateStr")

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

    # ==========================================
    # 🐛 调试区域 (如果还有bug，请截图这一块给我)
    # ==========================================
    with st.expander("🛠️ 调试信息 (如果日期不对请点我)", expanded=False):
        st.write("当前选中的日期:", st.session_state["selected_date"])
        if 'cal_data' in locals() and cal_data:
            st.json(cal_data) # 这会把日历返回的所有原始数据打印出来
