import streamlit as st

def check_password():
    """返回 True 代表密码正确，允许访问"""
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    st.markdown("### 🔒 请登录")
    pwd = st.text_input("请输入访问密码", type="password", key="pwd_input")
    
    if pwd:
        # 如果没配置secrets，默认密码是 123456
        correct_password = st.secrets.get("app_password", "123456")
        if pwd == correct_password:
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("密码错误")
    return False