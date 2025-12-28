import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🇨🇳 我们的足迹 (平面版)")
    st.caption(f"当前旅行家: {user_info['name']} | 🗺️ 清晰直观的 2D 视图")

    # --- 0. 连接 R2 ---
    if "cloudflare" not in st.secrets:
        st.error("❌ Secrets 配置缺失")
        return
    bucket_name = st.secrets["cloudflare"]["bucket_name"]

    @st.cache_resource
    def get_s3_client():
        return boto3.client(
            's3',
            endpoint_url=st.secrets["cloudflare"]["endpoint_url"],
            aws_access_key_id=st.secrets["cloudflare"]["access_key_id"],
            aws_secret_access_key=st.secrets["cloudflare"]["secret_access_key"]
        )
    s3 = get_s3_client()

    # --- 1. 数据读写逻辑 ---
    def get_locations():
        try:
            obj = s3.get_object(Bucket=bucket_name, Key=MAP_FILE)
            content = obj['Body'].read().decode('utf-8')
            if not content: return []
            return json.loads(content)
        except: return []

    def add_location(name, lat, lon, note):
        data = get_locations()
        new_loc = { "name": name, "lat": float(lat), "lon": float(lon), "note": note, "user": user_info['name'] }
        data.append(new_loc)
        try:
            s3.put_object(Bucket=bucket_name, Key=MAP_FILE, Body=json.dumps(data, ensure_ascii=False).encode('utf-8'), ContentType='application/json')
            return True
        except: return False

    def delete_location(index):
        data = get_locations()
        if 0 <= index < len(data):
            data.pop(index)
            s3.put_object(Bucket=bucket_name, Key=MAP_FILE, Body=json.dumps(data, ensure_ascii=False).encode('utf-8'), ContentType='application/json')
            return True
        return False

    # --- 2. 2D 地图展示区 ---
    locations = get_locations()
    
    # 构造数据
    if not locations:
        # 如果没有数据，显示一个演示点（为了不让地图报错）
        df = pd.DataFrame([{"name": "演示点(北京)", "lat": 39.9042, "lon": 116.4074, "note": "添加数据后消失", "user": "System"}])
        is_demo = True
    else:
        df = pd.DataFrame(locations)
        is_demo = False

    # 🌟 核心图层: 散点图层 (ScatterplotLayer)
    # 不用图片，直接画圆点，绝对能显示！
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=df,
        get_position='[lon, lat]',
        get_color=[255, 75, 75, 200],  # 红色 [R, G, B, A]
        get_line_color=[255, 255, 255],# 白色描边
        get_radius=10000,              # 半径 10km (随地图缩放)
        radius_min_pixels=5,           # 🔥 关键：保证缩小时点也不会消失，至少显示5像素
        radius_max_pixels=30,
        pickable=True,                 # 允许鼠标悬停
        filled=True,
        stroked=True,
        line_width_min_pixels=2,       # 描边宽度
    )

    # 🌟 2D 视角设定
    view_state = pdk.ViewState(
        latitude=36.0,      # 中国中心纬度
        longitude=105.0,    # 中国中心经度
        zoom=3.5,           # 缩放级别
        pitch=0,            # 🔥 0度 = 完全平面俯视
        bearing=0           # 不旋转
    )

    # 渲染地图
    st.pydeck_chart(pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        map_style="light",  # 使用浅色风格，像高德/谷歌地图
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"}
    ))

    if is_demo:
        st.info("👆 地图加载成功。当前是演示点，请在下方添加你的真实数据。")
    else:
        st.success(f"🚩 已点亮 **{len(locations)}** 个城市！鼠标悬停可看详情。")

    st.divider()

    # --- 3. 管理区 (逻辑不变) ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 添加足迹")
                st.markdown("<small>右键地图获取坐标</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点", placeholder="例如: 上海")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度", format="%.4f", value=31.2304)
                    with c2: lon = st.number_input("经度", format="%.4f", value=121.4737)
                    loc_note = st.text_input("备注", placeholder="外滩夜景")
                    if st.form_submit_button("📍 标记", use_container_width=True):
                        if loc_name:
                            add_location(loc_name, lat, lon, loc_note)
                            st.rerun()
        else:
            st.info("🔒 只有管理员可以添加足迹")

    with col_list:
        st.subheader("📝 足迹列表")
        if locations:
            for idx, loc in enumerate(reversed(locations)):
                original_idx = len(locations) - 1 - idx
                with st.expander(f"📍 {loc['name']}"):
                    st.caption(f"{loc['note']} | {loc['user']}")
                    # 显示坐标方便核对
                    st.markdown(f"<small style='color:grey'>坐标: {loc['lat']}, {loc['lon']}</small>", unsafe_allow_html=True)
                    if is_admin:
                        if st.button("🗑️ 删除", key=f"del_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
        else:
            st.caption("暂无记录")
