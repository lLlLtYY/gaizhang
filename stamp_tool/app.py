import streamlit as st

# 导入模块
from pages_logic.auth import get_current_user
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool
from pages_logic.guestbook import page_guestbook
# 导入新写的监控台
from pages_logic.admin_dashboard import page_admin_dashboard

# 1. 全局配置
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# 2. 身份验证
user_info = get_current_user()

if user_info:
    # --- 3. 侧边栏 ---
    st.sidebar.title("🚀 功能导航")
    
    # 用户卡片
    if user_info["role"] == "guest":
        st.sidebar.info("👀 当前身份: 访客")
        if st.sidebar.button("去登录"):
            del st.session_state["user_info"]
            st.rerun()
    else:
        st.sidebar.success(f"👤 已登录: {user_info['name']}")
        if st.sidebar.button("退出登录"):
            del st.session_state["user_info"]
            st.rerun()

    st.sidebar.divider()
    
    # 🌟 动态生成菜单逻辑 🌟
    # 默认大家都有这三个
    menu_options = ["💖 恋爱时光轴", "💬 公共留言板", "📝 文档盖章"]
    
    # 🔒 如果是管理员，偷偷加一个选项
    if user_info["role"] == "admin":
        menu_options.append("🛡️ 访客记录") # <--- 只有你能看见
    
    page = st.sidebar.radio("去往:", menu_options)
    
    # --- 4. 路由分发 ---
    if page == "📝 文档盖章":
        page_stamp_tool()
        
    elif page == "💖 恋爱时光轴":
        is_admin_for_gallery = (user_info["role"] == "admin")
        page_cloud_gallery(is_admin_for_gallery)
        
    elif page == "💬 公共留言板":
        page_guestbook(user_info)
        
    elif page == "🛡️ 访客记录":
        # 只有选了这个（意味着肯定是管理员）才加载这个页面
        page_admin_dashboard()
