import streamlit as st
from PIL import Image
import io
import fitz  # PyMuPDF，处理PDF的核心库
import os    # 用于检查本地文件是否存在

# ================================
# 1. 页面配置与密码保护
# ================================
st.set_page_config(page_title="云端盖章工具", page_icon="📝", layout="wide")

def check_password():
    """密码校验逻辑"""
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if st.session_state["password_correct"]:
        return True

    # 输入框
    st.markdown("### 🔒 访问受限")
    pwd_input = st.text_input("请输入访问密码", type="password", key="password_input")
    
    # 验证逻辑
    if pwd_input:
        # 注意：需要在 Streamlit Cloud 的 Secrets 里配置 app_password
        # 如果你在本地运行，没有配置 secrets，可以把下面这行改成 if pwd_input == "123456": 用于测试
        if "app_password" in st.secrets and pwd_input == st.secrets["app_password"]:
            st.session_state["password_correct"] = True
            st.rerun() # 密码正确，刷新页面进入
        elif "app_password" not in st.secrets:
            st.warning("⚠️ 尚未配置密码 (Secrets)，请在后台设置 app_password")
        else:
            st.error("😕 密码错误")
            
    return False

# ================================
# 2. 主程序逻辑
# ================================

if check_password():
    st.title("☁️ 内部专用文档盖章工具")
    st.caption("支持图片与 PDF · 自动加载云端默认印章 · 隐私保护")

    # --- 侧边栏：文件管理 ---
    with st.sidebar:
        st.header("📂 文件控制台")
        
        # 1. 上传待盖章文件
        doc_file = st.file_uploader("1. 上传文档 (底图)", type=["png", "jpg", "jpeg", "pdf"])
        
        st.divider()
        
        # 2. 印章选择逻辑
        st.subheader("印章设置")
        uploaded_stamp = st.file_uploader("临时上传新印章 (可选)", type=["png"], help="如果不传，将自动使用系统默认印章")
        
        # 确定最终使用的印章
        stamp_img = None
        import os

# 1. 获取当前脚本(app.py)所在的文件夹的绝对路径
        current_dir = os.path.dirname(os.path.abspath(__file__))


        DEFAULT_STAMP_PATH = os.path.join(current_dir, "default_stamp.png")

# --- 调试代码 (如果还报错，这行会告诉你文件夹里到底有啥) ---
# st.write(f"正在寻找印章: {DEFAULT_STAMP_PATH}")
# st.write(f"当前文件夹里的文件: {os.listdir(current_dir)}")


        if uploaded_stamp:
            # A计划：用户传了新的
            try:
                stamp_img = Image.open(uploaded_stamp).convert("RGBA")
                st.success("✅ 使用本次上传的印章")
            except:
                st.error("印章文件损坏")
        elif os.path.exists(DEFAULT_STAMP_PATH):
            # B计划：使用仓库里的默认印章
            try:
                stamp_img = Image.open(DEFAULT_STAMP_PATH).convert("RGBA")
                st.info("ℹ️ 已加载云端默认印章")
            except:
                st.error("默认印章文件读取失败")
        else:
            # C计划：啥都没有
            st.warning("⚠️ 未找到印章！请上传或在仓库中放入 default_stamp.png")

    # --- 核心处理区域 ---
    if doc_file and stamp_img:
        try:
            # 1. 识别文件类型
            file_type = doc_file.type
            is_pdf = "pdf" in file_type
            
            # 2. 准备预览图 (Preview)
            preview_img = None  # 这是一个 PIL Image 对象
            pdf_doc = None      # 这是一个 PyMuPDF 对象 (仅PDF模式用)
            
            if is_pdf:
                # PDF 模式：读取流 -> 打开文档 -> 渲染第一页为图片
                pdf_doc = fitz.open(stream=doc_file.read(), filetype="pdf")
                page = pdf_doc[0] # 默认处理第1页
                pix = page.get_pixmap(dpi=150) # 150 dpi 适合预览，生成真实文件时不用这个
                preview_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
                st.toast(f"已加载 PDF，共 {len(pdf_doc)} 页")
            else:
                # 图片模式
                preview_img = Image.open(doc_file).convert("RGBA")

            # 3. 布局：左边预览，右边调节
            col_preview, col_controls = st.columns([2, 1])

            with col_controls:
                st.subheader("🛠️ 参数调节")
                # 尺寸滑块
                scale = st.slider("缩放比例", 0.05, 1.0, 0.25, 0.01)
                # 位置滑块
                pos_x_percent = st.slider("水平位置 (X)", 0.0, 1.0, 0.8, 0.01)
                pos_y_percent = st.slider("垂直位置 (Y)", 0.0, 1.0, 0.8, 0.01)

            # 4. 实时计算预览效果
            # 逻辑：在 preview_img 上贴图，仅用于显示，不保存
            preview_w, preview_h = preview_img.size
            
            # 算出印章在预览图里的新大小
            stamp_ratio = stamp_img.height / stamp_img.width
            preview_stamp_w = int(preview_w * scale)
            preview_stamp_h = int(preview_stamp_w * stamp_ratio)
            
            # 算出印章在预览图里的坐标
            max_x = preview_w - preview_stamp_w
            max_y = preview_h - preview_stamp_h
            preview_x = int(max_x * pos_x_percent)
            preview_y = int(max_y * pos_y_percent)
            
            # 缩放印章用于预览
            preview_stamp_resized = stamp_img.resize((preview_stamp_w, preview_stamp_h))
            
            # 合成预览
            preview_final = preview_img.copy()
            preview_final.paste(preview_stamp_resized, (preview_x, preview_y), mask=preview_stamp_resized)
            
            with col_preview:
                st.image(preview_final, caption="效果预览 (所见即所得)", use_container_width=True)
                st.markdown("---")

            # 5. 生成最终文件 (Download)
            st.subheader("⬇️ 导出文件")
            if st.button("生成并下载", type="primary"):
                
                output_data = None
                output_name = ""
                output_mime = ""

                if is_pdf:
                    # === PDF 真实写入逻辑 ===
                    # 重新获取页面尺寸（PDF单位是点，不是像素，必须重新计算）
                    page_rect = page.rect
                    pdf_w = page_rect.width
                    pdf_h = page_rect.height
                    
                    # 计算真实尺寸
                    real_w = pdf_w * scale
                    real_h = real_w * stamp_ratio
                    
                    # 计算真实坐标
                    real_x = (pdf_w - real_w) * pos_x_percent
                    real_y = (pdf_h - real_h) * pos_y_percent
                    
                    # 定义插入位置矩形
                    rect = fitz.Rect(real_x, real_y, real_x + real_w, real_y + real_h)
                    
                    # 准备印章数据流 (将原始高清印章转为bytes)
                    img_byte_arr = io.BytesIO()
                    stamp_img.save(img_byte_arr, format='PNG')
                    
                    # 插入到PDF
                    page.insert_image(rect, stream=img_byte_arr.getvalue())
                    
                    # 导出
                    output_data = pdf_doc.tobytes()
                    output_name = "signed_document.pdf"
                    output_mime = "application/pdf"
                    
                else:
                    # === 图片 真实写入逻辑 ===
                    # 直接保存刚才预览生成的图即可
                    buf = io.BytesIO()
                    preview_final.save(buf, format="PNG")
                    output_data = buf.getvalue()
                    output_name = "signed_image.png"
                    output_mime = "image/png"

                # 显示下载按钮
                st.download_button(
                    label="点击保存文件",
                    data=output_data,
                    file_name=output_name,
                    mime=output_mime
                )
                st.success("文件已生成！")

        except Exception as e:
            st.error(f"处理过程中发生错误: {e}")
            # 调试用：显示详细报错
            # import traceback
            # st.text(traceback.format_exc())
            
    else:
        # 初始欢迎界面
        st.info("👋 请在左侧上传文档开始操作。")