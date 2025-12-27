import streamlit as st
import boto3
from streamlit_calendar import calendar # 引入新库
import datetime

def page_cloud_gallery():
    st.header("📅 我们的恋爱日历")
    
    if "cloudflare" not in st.secrets:
        st.error("请先配置 Secrets！")
        return

    bucket_name = st.secrets["cloudflare"]["bucket_name"]

    # --- 连接 R2 ---
    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
    s3 = get_s3_client()

    # ==========================================
    # 1. 核心逻辑：获取云端已有的日期 (扫描文件夹)
    # ==========================================
    def get_existing_dates():
        """扫描 R2，找出所有看起来像日期的文件夹 (例如 2023-05-20/)"""
        try:
            # 使用 Delimiter='/' 只列出文件夹，不列出里面的几千张照片，速度极快
            response = s3.list_objects_v2(Bucket=bucket_name, Delimiter='/')
            
            existing_dates = []
            if 'CommonPrefixes' in response:
                for prefix in response['CommonPrefixes']:
                    # prefix['Prefix'] 长这样: "2023-12-25/"
                    dir_name = prefix['Prefix'].strip('/') 
                    # 简单校验一下是不是日期格式 (YYYY-MM-DD)
                    try:
                        datetime.date.fromisoformat(dir_name)
                        existing_dates.append(dir_name)
                    except ValueError:
                        continue # 如果不是日期格式的文件夹（比如 old/），就忽略
            return existing_dates
        except Exception as e:
            st.error(f"扫描日历失败: {e}")
            return []

    # 获取所有有照片的日期
    active_dates = get_existing_dates()

    # ==========================================
    # 2. 配置日历组件
    # ==========================================
    
    # 把取到的日期转换成日历组件能看懂的 "Events"
    calendar_events = []
    for date_str in active_dates:
        calendar_events.append({
            "title": "❤️",     # 日历上显示的图标
            "start": date_str, # 日期
            "allDay": True,
            "backgroundColor": "#FF4B4B", # 红色高亮
            "borderColor": "#FF4B4B"
        })

    # 日历外观配置
    calendar_options = {
        "headerToolbar": {
            "left": "today",
            "center": "title",
            "right": "prev,next"
        },
        "initialView": "dayGridMonth",
    }

    # --- 渲染日历 ---
    # callbacks=['dateClick'] 允许点击空白日期
    cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick'])

    # ==========================================
    # 3. 处理交互：用户选了哪一天？
    # ==========================================
    
    selected_date = None

    # 情况A: 用户点击了红色的心形图标 (view event)
    if cal_data.get("eventClick"):
        selected_date = cal_data["eventClick"]["event"]["start"].split("T")[0]
    
    # 情况B: 用户点击了空白的格子 (select date)
    elif cal_data.get("dateClick"):
        selected_date = cal_data["dateClick"]["date"].split("T")[0]

    # 默认没选的时候，暂不显示上传区，或者显示今天
    if not selected_date:
        st.info("👆 请点击日历上的日期，查看或记录那天的回忆。")
        st.stop() # 停止往下运行，直到用户点击

    # ==========================================
    # 4. 选中日期后的：上传 & 展示
    # ==========================================
    st.divider()
    st.subheader(f"📅 {selected_date} 的回忆")

    # 定义这一天的专属文件夹，例如 "2023-12-25/"
    folder_prefix = f"{selected_date}/"

    # --- 上传区域 ---
    with st.expander(f"➕ 上传照片到 {selected_date}", expanded=False):
        uploaded_files = st.file_uploader("选择照片", type=["jpg", "png", "jpeg"], accept_multiple_files=True, key=f"up_{selected_date}")
        
        if uploaded_files:
            if st.button("确认保存", type="primary"):
                progress_bar = st.progress(0)
                for i, file in enumerate(uploaded_files):
                    # 存入对应日期文件夹
                    file_path = f"{folder_prefix}{file.name}"
                    s3.upload_fileobj(file, bucket_name, file_path)
                    progress_bar.progress((i + 1) / len(uploaded_files))
                
                st.success("上传成功！")
                st.rerun()

    # --- 展示区域 ---
    # 只列出这个日期文件夹下的照片
    try:
        response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
        
        if 'Contents' in response:
            files = response['Contents']
            # 按上传时间倒序
            files.sort(key=lambda x: x['LastModified'], reverse=True)
            
            cols = st.columns(3)
            for idx, obj in enumerate(files):
                file_key = obj['Key']
                # 去掉文件夹前缀，只显示文件名
                display_name = file_key.replace(folder_prefix, "")
                
                with cols[idx % 3]:
                    file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                    img_data = file_obj['Body'].read()
                    
                    st.image(img_data, use_container_width=True)
                    with st.popover("操作"):
                        st.download_button("⬇️ 下载", img_data, file_name=display_name)
                        if st.button("🗑️ 删除", key=f"del_{file_key}"):
                            s3.delete_object(Bucket=bucket_name, Key=file_key)
                            st.rerun()
        else:
            st.info(f"📭 {selected_date} 这一天还没有上传照片哦。")
            
    except Exception as e:
        st.error(f"读取失败: {e}")