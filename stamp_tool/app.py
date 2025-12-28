import streamlit as st

# 导入模块
from pages_logic.auth import get_current_user
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool
# 记得导入新写的留言板
from pages_logic.guestbook import page_guestbook

# 1. 全局配置 (必须是第一行代码)
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# 2. 身份验证 (核心改动)
# 程序运行到这里，如果没登录，会直接弹窗暂停。
# 只有用户点完按钮，rerun 之后，这里才会拿到 user_info 并继续往下跑
user_info = get_current_user()

if user_info:
    # --- 3. 侧边栏 ---
    st.sidebar.title("🚀 功能导航")
    
    # 显示当前用户卡片
    if user_info["role"] == "guest":
        st.sidebar.info("👀 当前身份: 访客")
        if st.sidebar.button("去登录"):
            # 清除状态，触发重新弹窗
            del st.session_state["user_info"]
            st.rerun()
    else:
        st.sidebar.success(f"👤 已登录: {user_info['name']}")
        if st.sidebar.button("退出登录"):
            del st.session_state["user_info"]
            st.rerun()

    st.sidebar.divider()
    
    # 页面选择
    page = st.sidebar.radio("去往:", ["💖 恋爱时光", "💬 公共留言板", "📝 文档盖章"])
    
    # --- 4. 路由分发 ---
    if page == "📝 文档盖章":
        page_stamp_tool()
        
    elif page == "💖 恋爱时光轴":
        # 如果是 admin，就给相册传 True (允许修改)
        # 如果是 user/guest，传 False (只读，虽然auth里已经分流了，这里双重保险)
        is_admin_for_gallery = (user_info["role"] == "admin")
        page_cloud_gallery(is_admin_for_gallery)
        
    elif page == "💬 公共留言板":
        page_guestbook(user_info)

# 如果 user_info 为 None (说明正在弹窗中)，程序就不会渲染下面的内容，界面更干净
