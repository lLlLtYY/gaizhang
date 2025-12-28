import streamlit as st

def get_current_user():
    """
    在侧边栏显示登录框
    返回: (username, is_admin)
    username: 当前输入的用户名
    is_admin: True(有修改权限) / False(仅查看)
    """
    
    st.sidebar.header("👤 用户登录")
    
    # 1. 获取用户名输入
    # key="login_user" 会自动保持状态，不会一刷新就没
    username = st.sidebar.text_input("请输入您的昵称", key="login_user", placeholder="例如: 123")
    
    # 2. 定义管理员名单 (只有这些人有权限修改)
    # ⚠️ 请在这里修改成你们真正的昵称！
    admin_users = ["小王子", "小公主", "admin0"] 
    
    # 3. 判断权限
    is_admin = False
    if username and username in admin_users:
        is_admin = True
        st.sidebar.success(f"🔓 已识别: {username}\n\n(您可以上传/删除/留言)")
    elif username:
        st.sidebar.info(f"👀 访客模式: {username}\n\n(仅供浏览)")
    else:
        st.sidebar.warning("☁️ 未登录 (仅供浏览)")
        
    return username, is_admin

