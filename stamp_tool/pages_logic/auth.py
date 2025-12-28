import streamlit as st

# 管理员名单 (拥有删除所有评论的权限)
ADMIN_USERS = ["小王子", "小公主", "admin"]

@st.dialog("👋 欢迎访问")
def login_dialog():
    """
    弹窗登录框
    """
    st.markdown("请告诉我们要如何称呼您？")
    st.markdown("_(输入昵称即可参与评论，跳过则只能浏览)_")
    
    username_input = st.text_input("您的昵称", placeholder="例如: 派大星")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 进入空间", type="primary", use_container_width=True):
            if username_input.strip():
                # 登录成功
                st.session_state["user_info"] = {
                    "name": username_input,
                    "role": "user" if username_input not in ADMIN_USERS else "admin"
                }
                st.rerun()
            else:
                st.warning("请先输入昵称哦~")
                
    with col2:
        if st.button("👀 暂不登录 (跳过)", use_container_width=True):
            # 游客模式
            st.session_state["user_info"] = {
                "name": "访客",
                "role": "guest"
            }
            st.rerun()

def get_current_user():
    """
    获取当前用户信息
    返回: user_info 字典 {"name": "xxx", "role": "user/admin/guest"}
    """
    # 如果还没登录，就强行弹窗
    if "user_info" not in st.session_state:
        login_dialog()
        # 弹窗弹出后脚本会暂停，直到用户操作并rerun，所以这里返回None即可
        return None
        
    return st.session_state["user_info"]
