import streamlit as st
import boto3
from streamlit_calendar import calendar
import datetime
import json

# ✅ 修复点1：这里必须接收 is_admin 参数
def page_cloud_gallery(is_admin):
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

    # --- 2. 修复工具函数 ---
    def fix_timezone_bug(iso_timestamp):
        if not iso_timestamp: return None
        try:
            dt_utc = datetime.datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
            dt_local = dt_utc + datetime.timedelta(hours=8)
            return dt_local.strftime("%Y-%m-%d")
        except:
            return iso_timestamp.split("T")[0]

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
    # 🔘 顶部控制区
    # ==========================================
    
    col_ctrl, col_info = st.columns([1, 3])
    
    with col_ctrl:
        with st.popover("📅 开启时光机 (选日期)", use_container_width=True):
            st.markdown("### 选择一天 ❤️")
            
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
                "aspectRatio": 1.8,
                "contentHeight": "auto",
                "selectable": True,
            }

            cal_data = calendar(events=calendar_events, options=calendar_options, callbacks=['dateClick', 'eventClick'], key="popover_cal")
            
            new_date = None
            if cal_data.get("eventClick"):
                e = cal_data["eventClick"]["event"]
                raw = e.get("startStr") or e.get("start")
                new_date = fix_timezone_bug(raw) if "T" in str(raw) else raw
            elif cal_data.get("dateClick"):
                d = cal_data["dateClick"]
                raw = d.get("dateStr") or d.get("date")
                new_date = fix_timezone_bug(raw) if "T" in str(raw) else raw

            if new_date and new_date != st.session_state["selected_date"]:
                st.session_state["selected_date"] = new_date
                st.rerun()

    with col_info:
        if st.session_state["selected_date"]:
            st.markdown(f"### 🎞️ {st.session_state['selected_date']}")
        else:
            st.markdown("### 👈 点击左侧按钮")

    st.divider()

    # ==========================================
    # 📝 每日留言区 (粉色皮肤 + 权限控制)
    # ==========================================
    
    if st.session_state["selected_date"]:
        current_date = st.session_state["selected_date"]
        folder_prefix = f"{current_date}/"
        comment_key = f"{folder_prefix}daily_comments.json"

        # 读取数据
        default_data = {"boy": "", "girl": ""}
        current_comments = default_data
        try:
            file_obj = s3.get_object(Bucket=bucket_name, Key=comment_key)
            file_content = file_obj['Body'].read().decode('utf-8')
            current_comments = json.loads(file_content)
        except Exception:
            pass

        st.markdown(f"#### 💌 {current_date} 的悄悄话")
        
        c_boy, c_girl = st.columns(2)
        
        # ✅ 权限判断：如果不是管理员，就禁止输入
        disable_input = not is_admin

        # --- 男生板块 ---
        with c_boy:
            st.info("超级无敌宇宙第一帅帅帅啊啊啊啊：")
            boy_text = st.text_area(
                "Boy", 
                value=current_comments.get("boy", ""), 
                height=120, 
                key=f"boy_txt_{current_date}",
                label_visibility="collapsed",
                placeholder="今天想对她说点什么..." if is_admin else "暂无留言",
                disabled=disable_input
            )

        # --- 女生板块 (粉色皮肤) ---
        with c_girl:
            st.markdown("""
            <div style="
                background-color: #FFEFF2; 
                padding: 16px; 
                border-radius: 8px; 
                border: 1px solid #FF9EAA; 
                color: #FF4B4B; 
                margin-bottom: 10px;
                font-size: 1rem;
            ">
                <strong>水仙大人：</strong>
            </div>
            """, unsafe_allow_html=True)
            
            girl_text = st.text_area(
                "Girl", 
                value=current_comments.get("girl", ""), 
                height=120, 
                key=f"girl_txt_{current_date}",
                label_visibility="collapsed",
                placeholder="记录下今天的心情吧..." if is_admin else "暂无留言",
                disabled=disable_input
            )

        # ✅ 只有管理员能看到保存按钮
        if is_admin:
            if st.button("💾 保存今天的留言", type="primary", use_container_width=True):
                new_data = {
                    "boy": boy_text,
                    "girl": girl_text,
                    "date": current_date
                }
                json_str = json.dumps(new_data, ensure_ascii=False)
                try:
                    s3.put_object(
                        Bucket=bucket_name, 
                        Key=comment_key, 
                        Body=json_str.encode('utf-8'),
                        ContentType='application/json'
                    )
                    st.toast("✅ 留言已保存！", icon="💕")
                except Exception as e:
                    st.error(f"保存失败: {e}")
        else:
            # 访客提示
            st.caption("🔒 登录指定账号后可编辑留言")

        st.divider()

        # ==========================================
        # 📸 照片墙区域 (权限控制)
        # ==========================================
        try:
            response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
            
            # ✅ 只有管理员能看到上传入口
            if is_admin:
                with st.expander(f"➕ 添加照片", expanded=False):
                    uploaded_files = st.file_uploader("选择照片", type=["jpg", "png", "jpeg"], accept_multiple_files=True, key=f"up_{current_date}")
                    if uploaded_files:
                        if st.button("开始上传", type="primary"):
                            bar = st.progress(0)
                            for i, f in enumerate(uploaded_files):
                                s3.upload_fileobj(f, bucket_name, f"{folder_prefix}{f.name}")
                                bar.progress((i+1)/len(uploaded_files))
                            st.success("上传完成")
                            st.rerun()

            valid_files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    if not obj['Key'].endswith('.json'):
                        valid_files.append(obj)
                
                valid_files.sort(key=lambda x: x['LastModified'], reverse=True)
                
                if valid_files:
                    cols = st.columns(3)
                    for idx, obj in enumerate(valid_files):
                        file_key = obj['Key']
                        with cols[idx % 3]:
                            file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                            img_data = file_obj['Body'].read()
                            st.image(img_data, use_container_width=True)
                            
                            # ✅ 只有管理员能看到删除按钮
                            if is_admin:
                                with st.popover("⚙️"):
                                    st.download_button("⬇️", img_data, file_name=file_key.split('/')[-1])
                                    if st.button("🗑️", key=f"del_{file_key}"):
                                        s3.delete_object(Bucket=bucket_name, Key=file_key)
                                        st.rerun()
                else:
                    st.info("📸 这一天还没有照片")
            else:
                st.info("👋 这一天是新的开始" + ("，快传张照片吧！" if is_admin else "。"))

        except Exception as e:
            st.error(str(e))
            
    else:
        st.markdown("""
        <div style="text-align: center; color: #ccc; margin-top: 50px;">
            <h1>⏳</h1>
            <p>点击上方按钮，回到那一天</p>
        </div>
        """, unsafe_allow_html=True)
