import streamlit as st

# 导入模块
from pages_logic.auth import get_current_user
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool
from pages_logic.guestbook import page_guestbook
from pages_logic.admin_dashboard import page_admin_dashboard
from pages_logic.game import page_game 
from pages_logic.travel_map import page_travel_map  # 👈 1. 导入地图模块
#from pages_logic.decision import page_decision_maker # 如果你之前加了决策转盘，记得也留着

# 全局配置
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# 身份验证
user_info = get_current_user()

if user_info:
    st.sidebar.title("🚀 功能导航")
    
    # ... (用户卡片代码不变) ...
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
    
    # 🌟 2. 菜单配置
    menu_options = [
        "💖 恋爱时光轴", 
        "🌍 足迹地图",  # 👈 新加的
        "💬 公共留言板", 
        "🎮 摸鱼游戏厅", 
        "📝 文档盖章"
    ]
    
    if user_info["role"] == "admin":
        menu_options.append("🛡️ 访客记录")
    
    page = st.sidebar.radio("去往:", menu_options)
    
    # 3. 路由分发
    if page == "📝 文档盖章":
        page_stamp_tool()
    elif page == "💖 恋爱时光轴":
        is_admin_for_gallery = (user_info["role"] == "admin")
        page_cloud_gallery(is_admin_for_gallery)
    elif page == "💬 公共留言板":
        page_guestbook(user_info)
    elif page == "🛡️ 访客记录":
        page_admin_dashboard()
    elif page == "🎮 摸鱼游戏厅":
        page_game(user_info)
    elif page == "🌍 足迹地图": # 👈 路由处理
        page_travel_map(user_info)

