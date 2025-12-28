import streamlit as st
import boto3
import json
import pandas as pd # 用 pandas 显示表格更好看

def page_admin_dashboard():
    st.header("🛡️ 管理员监控台")
    st.caption("查看最近的访客登录记录")

    if "cloudflare" not in st.secrets:
        st.error("Secrets 配置缺失")
        return

    # 1. 连接 R2
    s3 = boto3.client(
        's3',
        endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
        aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
        aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
    )
    bucket_name = st.secrets["cloudflare"]["bucket_name"]
    log_file = "login_logs.json"

    # 2. 读取日志
    try:
        obj = s3.get_object(Bucket=bucket_name, Key=log_file)
        logs = json.loads(obj['Body'].read().decode('utf-8'))
        
        if logs:
            # 3. 转换为表格显示
            df = pd.DataFrame(logs)
            # 重命名列名，显示更友好
            df = df.rename(columns={
                "time": "⏰ 访问时间", 
                "user": "👤 用户名", 
                "role": "🔑 身份"
            })
            
            # 显示数据概览
            col1, col2, col3 = st.columns(3)
            col1.metric("总访问人次", len(df))
            col2.metric("最新访客", df.iloc[0]["👤 用户名"])
            col3.metric("最新时间", df.iloc[0]["⏰ 访问时间"].split(" ")[1])
            
            st.divider()
            
            # 显示详细表格 (宽度铺满)
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            # 4. 清空日志按钮
            with st.expander("🗑️ 危险操作"):
                if st.button("清空所有日志"):
                    s3.delete_object(Bucket=bucket_name, Key=log_file)
                    st.success("日志已清空！")
                    st.rerun()
        else:
            st.info("暂无访问记录")
            
    except Exception:
        st.info("📜 日志文件尚未生成（可能是还没人登录过）")
