import streamlit as st
from PIL import Image
import io
import fitz  # PyMuPDF
import os
import boto3
from botocore.exceptions import NoCredentialsError

# ================================
# 0. 基础配置
# ================================
st.set_page_config(page_title="多功能云端助手", page_icon="☁️", layout="wide")

# --- 密码保护函数 ---
def check_password():
    """返回 True 代表密码正确，允许访问"""
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    st.markdown("### 🔒 请登录")
    pwd = st.text_input("请输入访问密码", type="password", key="pwd_input")
    
    # 验证逻辑
    if pwd:
        # 如果你没在Secrets设置密码，默认密码是 123456 (仅用于防止报错)
        correct_password = st.secrets.get("app_password", "123456")
        if pwd == correct_password:
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("密码错误")
    return False

# ================================
# 1. 功能模块：云端相册 (R2)
# ================================
def page_cloud_gallery():
    st.header("☁️ 云端相册 (Cloudflare R2)")
    st.caption(f"当前存储桶: {st.secrets['cloudflare']['bucket_name']}")

    # --- 连接 R2 ---
    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )

    s3 = get_s3_client()
    bucket_name = st.secrets["cloudflare"]["bucket_name"]

    # --- 上传区域 ---
    with st.expander("⬆️ 上传新照片", expanded=True):
        upload_file = st.file_uploader("选择照片上传", type=["png", "jpg", "jpeg", "webp"])
        if upload_file:
            if st.button("确认上传", type="primary"):
                with st.spinner("正在上传到云端..."):
                    try:
                        s3.upload_fileobj(upload_file, bucket_name, upload_file.name)
                        st.success(f"✅ {upload_file.name} 上传成功！")
                        # 清除上传缓存并刷新
                        st.rerun()
                    except Exception as e:
                        st.error(f"上传失败: {e}")

    st.divider()

    # --- 展示区域 ---
    try:
        # 获取文件列表
        response = s3.list_objects_v2(Bucket=bucket_name)
        if 'Contents' in response:
            all_files = response['Contents']
            # 按时间倒序排列（最新的在前面）
            all_files.sort(key=lambda x: x['LastModified'], reverse=True)
            
            # 布局：左侧列表，右侧预览
            col_list, col_view = st.columns([1, 2])
            
            with col_list:
                st.subheader("📄 文件列表")
                # 提取文件名
                file_names = [obj['Key'] for obj in all_files]
                selected_file_name = st.radio("选择一张查看：", file_names)

            with col_view:
                st.subheader("🖼️ 图片预览")
                if selected_file_name:
                    # 下载图片数据
                    file_obj = s3.get_object(Bucket=bucket_name, Key=selected_file_name)
                    file_content = file_obj['Body'].read()
                    
                    # 显示
                    st.image(file_content, caption=selected_file_name, use_container_width=True)
                    
                    # 下载按钮
                    st.download_button(
                        label="⬇️ 下载原图",
                        data=file_content,
                        file_name=selected_file_name,
                        mime="image/jpeg"
                    )
                    
                    # 删除按钮
                    if st.button(f"🗑️ 删除 {selected_file_name}"):
                        s3.delete_object(Bucket=bucket_name, Key=selected_file_name)
                        st.warning("已删除，正在刷新...")
                        st.rerun()
        else:
            st.info("📭 存储桶是空的，快去上传第一张照片吧！")
            
    except Exception as e:
        st.error(f"无法连接到云存储: {e}")

# ================================
# 2. 功能模块：文档盖章
# ================================
def page_stamp_tool():
    st.header("📝 文档盖章工具")
    
    # --- 侧边栏控制 ---
    st.sidebar.subheader("📂 盖章文件控制")
    
    # 1. 上传文档
    doc_file = st.sidebar.file_uploader("1. 上传底图/PDF", type=["png", "jpg", "pdf"])
    
    # 2. 寻找印章 (优先级: 上传 > 默认)
    uploaded_stamp = st.sidebar.file_uploader("2. 上传印章 (可选)", type=["png"])
    
    # 自动寻找同级目录下的默认印章
    current_dir = os.path.dirname(os.path.abspath(__file__))
    default_stamp_path = os.path.join(current_dir, "default_stamp.png")
    
    stamp_img = None
    if uploaded_stamp:
        stamp_img = Image.open(uploaded_stamp).convert("RGBA")
        st.sidebar.success("✅ 使用上传印章")
    elif os.path.exists(default_stamp_path):
        stamp_img = Image.open(default_stamp_path).convert("RGBA")
        st.sidebar.info("ℹ️ 使用默认印章")
    else:
        st.sidebar.warning("⚠️ 未找到 default_stamp.png")

    # --- 盖章逻辑 ---
    if doc_file and stamp_img:
        # 识别类型
        is_pdf = "pdf" in doc_file.type
        
        # 准备预览图
        if is_pdf:
            pdf_doc = fitz.open(stream=doc_file.read(), filetype="pdf")
            page = pdf_doc[0]
            pix = page.get_pixmap(dpi=150)
            preview_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
        else:
            preview_img = Image.open(doc_file).convert("RGBA")

        # 布局
        col_view, col_ctrl = st.columns([3, 1])
        
        with col_ctrl:
            st.subheader("参数调节")
            scale = st.slider("大小缩放", 0.05, 1.0, 0.25)
            pos_x = st.slider("水平位置", 0.0, 1.0, 0.8)
            pos_y = st.slider("垂直位置", 0.0, 1.0, 0.8)

        # 实时合成预览
        preview_w, preview_h = preview_img.size
        stamp_ratio = stamp_img.height / stamp_img.width
        
        # 计算预览尺寸
        p_stamp_w = int(preview_w * scale)
        p_stamp_h = int(p_stamp_w * stamp_ratio)
        p_stamp_resized = stamp_img.resize((p_stamp_w, p_stamp_h))
        
        # 计算预览坐标
        p_x = int((preview_w - p_stamp_w) * pos_x)
        p_y = int((preview_h - p_stamp_h) * pos_y)
        
        # 合成
        final_preview = preview_img.copy()
        final_preview.paste(p_stamp_resized, (p_x, p_y), mask=p_stamp_resized)
        
        with col_view:
            st.image(final_preview, caption="效果预览", use_container_width=True)

        # 导出按钮
        st.divider()
        if st.button("✨ 生成并下载结果", type="primary"):
            output_data = None
            output_name = ""
            output_mime = ""
            
            if is_pdf:
                # PDF 真实写入
                page_rect = page.rect
                real_w = page_rect.width * scale
                real_h = real_w * stamp_ratio
                real_x = (page_rect.width - real_w) * pos_x
                real_y = (page_rect.height - real_h) * pos_y
                
                rect = fitz.Rect(real_x, real_y, real_x + real_w, real_y + real_h)
                
                byte_io = io.BytesIO()
                stamp_img.save(byte_io, format="PNG")
                page.insert_image(rect, stream=byte_io.getvalue())
                
                output_data = pdf_doc.tobytes()
                output_name = "stamped.pdf"
                output_mime = "application/pdf"
            else:
                # 图片直接保存
                buf = io.BytesIO()
                final_preview.save(buf, format="PNG")
                output_data = buf.getvalue()
                output_name = "stamped.png"
                output_mime = "image/png"
            
            st.download_button("⬇️ 点击下载", output_data, output_name, output_mime)
    else:
        st.info("👈 请在左侧上传文件以开始使用")

# ================================
# 3. 主程序入口 (导航栏)
# ================================

# 只有密码验证通过才显示内容
if check_password():
    
    # 侧边栏导航
    st.sidebar.title("🚀 功能导航")
    page = st.sidebar.radio("去往:", ["📝 文档盖章", "☁️ 云端相册"])
    
    st.sidebar.divider()
    
    # 页面路由
    if page == "📝 文档盖章":
        page_stamp_tool()
    elif page == "☁️ 云端相册":
        page_cloud_gallery()