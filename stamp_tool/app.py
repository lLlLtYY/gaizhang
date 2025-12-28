import streamlit as st

# 导入模块
from pages_logic.auth import get_current_user
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool

# 1. 全局配置
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# 2. 获取当前用户权限 (不再拦截，而是获取状态)
current_user, is_admin = get_current_user()

# 3. 侧边栏导航
st.sidebar.title("🚀 功能导航")
page = st.sidebar.radio("去往:", ["💖 恋爱时光轴", "📝 文档盖章"])
st.sidebar.divider()

# 4. 路由分发 (把 is_admin 权限传给页面函数)
if page == "📝 文档盖章":
    # 盖章工具通常不需要权限控制，或者你也想控制的话可以传参
    page_stamp_tool()
    
elif page == "💖 恋爱时光轴":
    # 关键：把 is_admin 传进去，让相册决定是否显示上传按钮
    page_cloud_gallery(is_admin)
