import streamlit as st
import boto3

def page_cloud_gallery():
    st.header("💖 我们的恋爱时光轴")
    
    # 检查配置是否存在
    if "cloudflare" not in st.secrets:
        st.error("未配置 Cloudflare Secrets，请检查后台设置。")
        return

    bucket_name = st.secrets["cloudflare"]["bucket_name"]

    # --- 连接 R2 ---
    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
    
    try:
        s3 = get_s3_client()
    except Exception as e:
        st.error(f"连接云存储失败: {e}")
        return

    # --- 1. 约会选择器 ---
    col1, col2 = st.columns([1, 3])
    with col1:
        date_num = st.number_input("🌹 第几次约会？", min_value=1, value=1, step=1)
    
    folder_prefix = f"date_{date_num}/"

    with col2:
        st.info(f"正在查看：第 **{date_num}** 次约会的照片")

    # --- 2. 上传区域 ---
    with st.expander(f"➕ 添加照片到 [第 {date_num} 次约会]", expanded=False):
        uploaded_files = st.file_uploader("选择照片 (支持多选)", type=["jpg", "png", "jpeg", "webp"], accept_multiple_files=True)
        
        if uploaded_files:
            if st.button("开始上传", type="primary"):
                progress_bar = st.progress(0)
                total_files = len(uploaded_files)
                
                for i, file in enumerate(uploaded_files):
                    file_path = f"{folder_prefix}{file.name}"
                    try:
                        s3.upload_fileobj(file, bucket_name, file_path)
                    except Exception as e:
                        st.error(f"上传 {file.name} 失败: {e}")
                    progress_bar.progress((i + 1) / total_files)
                
                st.success(f"成功上传 {total_files} 张照片！")
                st.rerun()

    st.divider()

    # --- 3. 展示区域 ---
    try:
        response = s3.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
        
        if 'Contents' in response:
            all_files = response['Contents']
            all_files.sort(key=lambda x: x['LastModified'], reverse=True)
            
            st.caption(f"📅 第 {date_num} 次约会共有 {len(all_files)} 张照片")
            
            cols = st.columns(3)
            for idx, obj in enumerate(all_files):
                file_key = obj['Key']
                display_name = file_key.replace(folder_prefix, "")
                
                with cols[idx % 3]:
                    file_obj = s3.get_object(Bucket=bucket_name, Key=file_key)
                    img_data = file_obj['Body'].read()
                    st.image(img_data, use_container_width=True)
                    
                    with st.popover("操作"):
                        st.caption(display_name)
                        st.download_button("⬇️ 下载", img_data, file_name=display_name)
                        if st.button("🗑️ 删除", key=f"del_{file_key}"):
                            s3.delete_object(Bucket=bucket_name, Key=file_key)
                            st.rerun()
        else:
            st.info(f"📭 第 {date_num} 次约会还没有照片。")
            
    except Exception as e:
        st.error(f"读取相册失败: {e}")