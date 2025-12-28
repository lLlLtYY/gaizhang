import streamlit as st
import boto3
import json
from datetime import datetime

# 管理员名单
ADMIN_USERS = ["小王子", "小公主", "admin"]
# 日志文件名
LOG_FILE = "login_logs.json"

def save_login_log(username, role):
    """
    ☁️ 悄悄把登录记录保存到 R2
    """
    if "cloudflare" not in st.secrets:
        return # 没配置就不存了，防止报错

    try:
        # 1. 连接 R2
        s3 = boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
        bucket_name = st.secrets["cloudflare"]["bucket_name"]

        # 2. 读取旧日志
        logs = []
        try:
            obj = s3.get_object(Bucket=bucket_name, Key=LOG_FILE)
            logs = json.loads(obj['Body'].read().decode('utf-8'))
        except Exception:
            pass # 文件不存在也没事，创建个新的

        # 3. 追加新记录 (插到最前面，最新的在上面)
        new_record = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "user": username,
            "role": role,
            "device": "Browser" # 简单标识
        }
        logs.insert(0, new_record)

        # 4. 只保留最近 1000 条 (防止文件无限膨胀)
        if len(logs) > 1000:
            logs = logs[:1000]

        # 5. 写回 R2
        s3.put_object(
            Bucket=bucket_name,
            Key=LOG_FILE,
            Body=json.dumps(logs, ensure_ascii=False).encode('utf-8'),
            ContentType='application/json'
        )
    except Exception as e:
        print(f"日志记录失败: {e}") # 后台打印一下，不打扰用户

@st.dialog("👋 欢迎访问")
def login_dialog():
    st.markdown("请告诉我们要如何称呼您？")
    st.markdown("_(输入昵称即可参与评论，跳过则只能浏览)_")
    
    username_input = st.text_input("您的昵称", placeholder="例如: 派大星")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 进入空间", type="primary", use_container_width=True):
            if username_input.strip():
                role = "user" if username_input not in ADMIN_USERS else "admin"
                # ✅ 记录日志
                save_login_log(username_input, role)
                
                st.session_state["user_info"] = {
                    "name": username_input,
                    "role": role
                }
                st.rerun()
            else:
                st.warning("请先输入昵称哦~")
                
    with col2:
        if st.button("👀 暂不登录 (跳过)", use_container_width=True):
            # ✅ 记录访客日志
            save_login_log("访客(未登录)", "guest")
            
            st.session_state["user_info"] = {
                "name": "访客",
                "role": "guest"
            }
            st.rerun()

def get_current_user():
    if "user_info" not in st.session_state:
        login_dialog()
        return None
    return st.session_state["user_info"]
