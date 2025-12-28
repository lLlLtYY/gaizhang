import streamlit as st
import boto3
import json
import uuid
from datetime import datetime
from .auth import ADMIN_USERS

def page_guestbook(user_info):
    st.header("💬 公共留言板")
    st.caption(f"当前身份: {user_info['name']}")

    # --- 0. 连接 R2 ---
    if "cloudflare" not in st.secrets:
        st.error("❌ 请先配置 Secrets！")
        return
    
    bucket_name = st.secrets["cloudflare"]["bucket_name"]
    # 留言板的数据文件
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
        # 如果文件不存在，就当做空列表
        comments = []

    # --- 2. 发布留言区 (仅限已登录用户) ---
    if user_info["role"] != "guest":
        with st.container(border=True):
            col_in, col_btn = st.columns([4, 1])
            with col_in:
                new_msg = st.text_input("说点什么吧...", key="new_comment_input")
            with col_btn:
                st.write("") # 占位对齐
                st.write("") 
                if st.button("发送", type="primary", use_container_width=True):
                    if new_msg:
                        # 构造新留言
                        new_item = {
                            "id": str(uuid.uuid4()), # 唯一ID
                            "user": user_info["name"],
                            "text": new_msg,
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M")
                        }
                        # 加到最前面
                        comments.insert(0, new_item)
                        
                        # 保存回 R2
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

    # --- 3. 展示留言区 (带权限删除) ---
    st.subheader(f"最新留言 ({len(comments)})")
    
    if not comments:
        st.write("还没有人留言，快来抢沙发~")
    
    for item in comments:
        # 使用 chat_message 组件让界面像聊天记录一样好看
        # 根据是不是自己，显示在左边或右边 (可选，这里统一放左边)
        with st.chat_message("user", avatar="👤"):
            # 第一行：用户名 + 时间
            st.markdown(f"**{item['user']}** <span style='color:grey; font-size:0.8em; margin-left:10px'>{item['time']}</span>", unsafe_allow_html=True)
            
            # 第二行：内容 + 删除按钮
            col_text, col_del = st.columns([5, 0.5])
            with col_text:
                st.write(item['text'])
            
            with col_del:
                # 权限判断核心逻辑：
                # 1. 我是管理员 (user_info['role'] == 'admin')
                # 2. 这条留言是我写的 (user_info['name'] == item['user'])
                is_admin = user_info.get("role") == "admin"
                is_author = user_info.get("name") == item.get("user")
                
                if is_admin or is_author:
                    if st.button("🗑️", key=f"del_{item['id']}", help="删除这条留言"):
                        # 从列表中移除
                        comments = [c for c in comments if c['id'] != item['id']]
                        # 更新云端
                        s3.put_object(
                            Bucket=bucket_name,
                            Key=json_key,
                            Body=json.dumps(comments, ensure_ascii=False).encode('utf-8'),
                            ContentType='application/json'
                        )
                        st.rerun()
