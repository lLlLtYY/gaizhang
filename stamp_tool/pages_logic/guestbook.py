import streamlit as st
import boto3
import json
import uuid
from datetime import datetime
from .auth import ADMIN_USERS

def page_guestbook(user_info):
    st.header("💬 公共留言板")
    
    # 界面上显示当前身份 (如果是 admin 就显示管理员，否则显示原名)
    display_identity = "管理员" if user_info['name'] == "admin" else user_info['name']
    st.caption(f"当前身份: {display_identity}")

    # --- 0. 连接 R2 ---
    if "cloudflare" not in st.secrets:
        st.error("❌ 请先配置 Secrets！")
        return
    
    bucket_name = st.secrets["cloudflare"]["bucket_name"]
    json_key = "global_guestbook.json"

    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
    s3 = get_s3_client()

    # --- 1. 读取留言 ---
    comments = []
    try:
        file_obj = s3.get_object(Bucket=bucket_name, Key=json_key)
        content = file_obj['Body'].read().decode('utf-8')
        comments = json.loads(content)
    except Exception:
        comments = []

    # --- 2. 发布留言区 ---
    if user_info["role"] != "guest":
        with st.container(border=True):
            col_in, col_btn = st.columns([4, 1])
            with col_in:
                new_msg = st.text_input("说点什么吧...", key="new_comment_input")
            with col_btn:
                st.write("") 
                st.write("") 
                if st.button("发送", type="primary", use_container_width=True):
                    if new_msg:
                        # 🔥 核心修改：如果是 admin，名字强制替换为 '管理员' 🔥
                        author_name = user_info["name"]
                        if author_name == "admin":
                            author_name = "管理员"

                        new_item = {
                            "id": str(uuid.uuid4()),
                            "user": author_name, # 这里存进去的就是"管理员"了
                            "text": new_msg,
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
                        }
                        
                        comments.insert(0, new_item)
                        
                        s3.put_object(
                            Bucket=bucket_name,
                            Key=json_key,
                            Body=json.dumps(comments, ensure_ascii=False).encode('utf-8'),
                            ContentType='application/json'
                        )
                        st.toast("发送成功！")
                        st.rerun()
    else:
        st.info("🔒 您当前是访客模式，登录后即可发表评论。")

    st.divider()

    # --- 3. 展示留言区 ---
    st.subheader(f"最新留言 ({len(comments)})")
    
    if not comments:
        st.write("还没有人留言，快来抢沙发~")
    
    for item in comments:
        # 特殊显示：如果是管理员发的，头像换成 👑
        avatar = "👑" if item['user'] == "管理员" else "👤"
        
        with st.chat_message("user", avatar=avatar):
            # 名字标红显示，彰显尊贵
            if item['user'] == "管理员":
                user_display = f"<span style='color:#FF4B4B; font-weight:bold;'>{item['user']}</span>"
            else:
                user_display = f"**{item['user']}**"

            st.markdown(f"{user_display} <span style='color:grey; font-size:0.8em; margin-left:10px'>{item['time']}</span>", unsafe_allow_html=True)
            
            col_text, col_del = st.columns([5, 0.5])
            with col_text:
                st.write(item['text'])
            
            with col_del:
                # 删除权限逻辑：
                # 1. 管理员 (role=admin) 可以删任何人
                # 2. 普通人只能删自己的 (判断名字是否一致)
                # 注意：因为admin发出去的名字变成了"管理员"，所以这里要特殊处理一下判断逻辑
                
                is_admin = (user_info.get("role") == "admin")
                # 如果当前登录名是admin，那他就是"管理员"这条留言的作者
                is_author_admin = (user_info.get("name") == "admin" and item.get("user") == "管理员")
                is_author_normal = (user_info.get("name") == item.get("user"))
                
                if is_admin or is_author_admin or is_author_normal:
                    if st.button("🗑️", key=f"del_{item['id']}", help="删除"):
                        comments = [c for c in comments if c['id'] != item['id']]
                        s3.put_object(
                            Bucket=bucket_name,
                            Key=json_key,
                            Body=json.dumps(comments, ensure_ascii=False).encode('utf-8'),
                            ContentType='application/json'
                        )
                        st.rerun()
