import streamlit as st

# 导入模块
from pages_logic.auth import get_current_user
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool
from pages_logic.guestbook import page_guestbook
from pages_logic.admin_dashboard import page_admin_dashboard
from pages_logic.game import page_game # 👈 确保引入了游戏模块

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
    
    # 🌟 菜单配置
    # 我把名字改成了 "🎮 摸鱼游戏厅"，因为它现在包含了三个游戏
    menu_options = ["💖 恋爱时光轴", "💬 公共留言板", "🎮 摸鱼游戏厅", "📝 文档盖章"]
    
    # 管理员特权菜单
    if user_info["role"] == "admin":
        menu_options.append("🛡️ 访客记录")
    
    page = st.sidebar.radio("去往:", menu_options)
    
    # --- 4. 路由分发 ---
    if page == "📝 文档盖章":
        page_stamp_tool()
        
    elif page == "💖 恋爱时光轴":
        # 只有管理员能编辑相册
        is_admin_for_gallery = (user_info["role"] == "admin")
        page_cloud_gallery(is_admin_for_gallery)
        
    elif page == "💬 公共留言板":
        page_guestbook(user_info)
        
    elif page == "🛡️ 访客记录":
        page_admin_dashboard()
        
    elif page == "🎮 摸鱼游戏厅": # 👈 这里必须和上面的菜单名字完全一致！
        page_game(user_info)
