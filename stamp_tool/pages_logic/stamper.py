import streamlit as st
from PIL import Image
import io
import fitz  # PyMuPDF
import os

def page_stamp_tool():
    st.header("📝 文档盖章工具")
    
    st.sidebar.subheader("📂 盖章文件控制")
    
    doc_file = st.sidebar.file_uploader("1. 上传底图/PDF", type=["png", "jpg", "pdf"])
    uploaded_stamp = st.sidebar.file_uploader("2. 上传印章 (可选)", type=["png"])
    
    # --- 路径修正逻辑 ---
    # 获取当前文件(stamper.py)的目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 获取父级目录 (gaizhang/)
    parent_dir = os.path.dirname(current_dir)
    default_stamp_path = os.path.join(parent_dir, "default_stamp.png")
    
    stamp_img = None
    if uploaded_stamp:
        stamp_img = Image.open(uploaded_stamp).convert("RGBA")
        st.sidebar.success("✅ 使用上传印章")
    elif os.path.exists(default_stamp_path):
        stamp_img = Image.open(default_stamp_path).convert("RGBA")
        st.sidebar.info("ℹ️ 使用默认印章")
    else:
        st.sidebar.warning(f"⚠️ 未找到默认印章")

    # --- 盖章核心逻辑 ---
    if doc_file and stamp_img:
        is_pdf = "pdf" in doc_file.type
        
        if is_pdf:
            pdf_doc = fitz.open(stream=doc_file.read(), filetype="pdf")
            page = pdf_doc[-1]
            pix = page.get_pixmap(dpi=150)
            preview_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
        else:
            preview_img = Image.open(doc_file).convert("RGBA")

        col_view, col_ctrl = st.columns([3, 1])
        
        with col_ctrl:
            st.subheader("参数调节")
            scale = st.slider("大小缩放", 0.05, 1.0, 0.25)
            pos_x = st.slider("水平位置", 0.0, 1.0, 0.8)
            pos_y = st.slider("垂直位置", 0.0, 1.0, 0.8)

        preview_w, preview_h = preview_img.size
        stamp_ratio = stamp_img.height / stamp_img.width
        
        p_stamp_w = int(preview_w * scale)
        p_stamp_h = int(p_stamp_w * stamp_ratio)
        p_stamp_resized = stamp_img.resize((p_stamp_w, p_stamp_h))
        
        p_x = int((preview_w - p_stamp_w) * pos_x)
        p_y = int((preview_h - p_stamp_h) * pos_y)
        
        final_preview = preview_img.copy()
        final_preview.paste(p_stamp_resized, (p_x, p_y), mask=p_stamp_resized)
        
        with col_view:
            st.image(final_preview, caption="效果预览", use_container_width=True)

        st.divider()
        if st.button("✨ 生成并下载结果", type="primary"):
            output_data = None
            output_name = ""
            output_mime = ""
            
            if is_pdf:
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
                buf = io.BytesIO()
                final_preview.save(buf, format="PNG")
                output_data = buf.getvalue()
                output_name = "stamped.png"
                output_mime = "image/png"
            
            st.download_button("⬇️ 点击下载", output_data, output_name, output_mime)
    else:

        st.info("👈 请在左侧上传文件以开始使用")
