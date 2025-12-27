import streamlit as st

# 从我们刚才写的子文件夹里导入功能
from pages_logic.auth import check_password
from pages_logic.gallery import page_cloud_gallery
from pages_logic.stamper import page_stamp_tool

# 1. 基础配置
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# 2. 检查密码
if check_password():
    
    # 3. 侧边栏导航
    st.sidebar.title("🚀 功能导航")
    
    # 你可以在这里随意加新的页面选项
    page = st.sidebar.radio("去往:", ["📝 文档盖章", "💖 恋爱时光轴"])
    
    st.sidebar.divider()
    
    # 4. 根据选择加载不同的模块文件
    if page == "📝 文档盖章":
        page_stamp_tool()
        
    elif page == "💖 恋爱时光轴":
        page_cloud_gallery()