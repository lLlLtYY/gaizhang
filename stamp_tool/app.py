import streamlit as st
from PIL import Image
import io

# 设置网页标题和图标
st.set_page_config(page_title="在线盖章工具", page_icon="📝")

st.title("📱 简易文档盖章工具")
st.write("上传文档和印章，在线合成。")

# --- 步骤 1: 上传文件 ---
col1, col2 = st.columns(2)
with col1:
    doc_file = st.file_uploader("1. 上传文档 (底图)", type=["png", "jpg", "jpeg"])
with col2:
    stamp_file = st.file_uploader("2. 上传印章 (透明底)", type=["png"])

if doc_file and stamp_file:
    # --- 步骤 2: 读取图片 ---
    try:
        # 打开图片并转换为 RGBA (处理透明度)
        base_img = Image.open(doc_file).convert("RGBA")
        stamp_img = Image.open(stamp_file).convert("RGBA")
        
        st.divider()
        st.subheader("🛠️ 调整印章设置")

        # --- 步骤 3: 交互式控件 (这是 Web App 最强的地方) ---
        
        # 3.1 调整印章大小
        # 默认印章宽度为文档宽度的 1/4
        default_scale = 0.25 
        scale = st.slider("印章大小缩放", min_value=0.05, max_value=1.0, value=default_scale, step=0.01)
        
        # 计算调整后的大小
        stamp_ratio = stamp_img.height / stamp_img.width
        new_width = int(base_img.width * scale)
        new_height = int(new_width * stamp_ratio)
        stamp_resized = stamp_img.resize((new_width, new_height))

        # 3.2 调整印章位置
        # 使用滑块控制 X 和 Y 坐标（百分比形式，适配不同分辨率）
        col_x, col_y = st.columns(2)
        with col_x:
            pos_x_percent = st.slider("左右位置 (X)", 0.0, 1.0, 0.8) # 默认靠右
        with col_y:
            pos_y_percent = st.slider("上下位置 (Y)", 0.0, 1.0, 0.8) # 默认靠下

        # 将百分比转换为实际像素坐标
        # 限制坐标范围，防止印章完全跑出画面
        max_x = base_img.width - stamp_resized.width
        max_y = base_img.height - stamp_resized.height
        
        pos_x = int(max_x * pos_x_percent)
        pos_y = int(max_y * pos_y_percent)

        # --- 步骤 4: 合成图片 ---
        # 创建一个底图的副本用于合成
        combined_img = base_img.copy()
        # paste(前景, 坐标, 遮罩)，mask=stamp_resized 确保透明背景不变成白色
        combined_img.paste(stamp_resized, (pos_x, pos_y), mask=stamp_resized)

        # --- 步骤 5: 显示与下载 ---
        st.image(combined_img, caption="效果预览", use_container_width=True)

        # 将图片保存到内存中，准备下载
        buf = io.BytesIO()
        # 转换回 RGB 避免某些设备兼容性问题 (如果不需要透明背景)
        # 或者保持 RGBA 保存为 PNG
        combined_img.save(buf, format="PNG")
        byte_im = buf.getvalue()

        st.download_button(
            label="⬇️ 下载盖好章的图片",
            data=byte_im,
            file_name="stamped_document.png",
            mime="image/png"
        )

    except Exception as e:
        st.error(f"处理出错: {e}")

else:
    st.info("请先上传文档和印章图片以开始操作。")