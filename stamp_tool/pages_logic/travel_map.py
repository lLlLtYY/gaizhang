import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

# 🇨🇳 中国地图的高精度 GeoJSON 数据源 (阿里云 DataV)
CHINA_GEOJSON_URL = "https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json"

def page_travel_map(user_info):
    st.header("🇨🇳 我们的足迹 (3D中国版)")
    st.caption(f"当前旅行家: {user_info['name']} | 丈量祖国大好河山")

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

    # --- 2. 3D 地图展示区 ---
    locations = get_locations()
    
    # 构造数据
    if not locations:
        # 如果没有数据，给个演示点 (天安门)，防止报错，同时也为了展示效果
        df = pd.DataFrame([{"name": "北京 (演示)", "lat": 39.9042, "lon": 116.4074, "note": "请添加你的足迹", "user": "System"}])
        is_demo = True
    else:
        df = pd.DataFrame(locations)
        is_demo = False

    # 🌟 图层 1: 中国底座层 (GeoJsonLayer)
    # 这就是让地图变成“3D沙盘”的关键
    china_layer = pdk.Layer(
        "GeoJsonLayer",
        data=CHINA_GEOJSON_URL,
        opacity=0.8,
        stroked=True,       # 显示边界线
        filled=True,        # 填充颜色
        extruded=True,      # 🔥 开启 3D 拔高效果
        wireframe=True,     # 显示网格线，增加科技感
        get_elevation=50000,# 每个省份拔高 50km，形成板块感
        get_fill_color=[30, 41, 59],   # 板块颜色 (深蓝灰色)
        get_line_color=[255, 255, 255],# 边界线颜色 (白色)
        pickable=True,      # 允许鼠标悬停查看省份
    )

    # 🌟 图层 2: 足迹立柱层 (ColumnLayer)
    # 你的打卡点
    footprint_layer = pdk.Layer(
        "ColumnLayer",
        data=df,
        get_position='[lon, lat]',
        get_elevation=150000,     # 立柱高度 150km (要比底座高，才能突出来)
        radius=15000,             # 立柱粗细
        elevation_scale=1,
        get_fill_color=[255, 75, 75, 255], # 亮红色
        pickable=True,
        auto_highlight=True,
    )

    # 🌟 视角设定
    view_state = pdk.ViewState(
        latitude=34.0,      # 中国中心
        longitude=105.0,
        zoom=3.2,           # 缩放大小
        pitch=50,           # 倾斜角度
        bearing=0
    )

    # 渲染地图
    st.pydeck_chart(pdk.Deck(
        layers=[china_layer, footprint_layer], # 叠加两层
        initial_view_state=view_state,
        map_style=None,     # 🔥 关键：设为 None，移除原本的世界地图背景，只剩黑底
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"} # 鼠标悬停显示
    ))

    if is_demo:
        st.info("👆 这是 3D 中国底座演示。请在下方添加你的真实足迹，点亮地图！")
    else:
        st.success(f"🚩 已在祖国大地上插旗 **{len(locations)}** 处！(右键拖动可旋转模型)")

    st.divider()

    # --- 3. 管理区 (逻辑不变) ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 3D 插旗")
                st.markdown("<small>右键地图获取 (纬度, 经度)</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点", placeholder="例如: 西安")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度", format="%.4f", value=34.3416)
                    with c2: lon = st.number_input("经度", format="%.4f", value=108.9398)
                    loc_note = st.text_input("备注", placeholder="兵马俑")
                    if st.form_submit_button("📍 立柱打卡", use_container_width=True):
                        if loc_name:
                            add_location(loc_name, lat, lon, loc_note)
                            st.rerun()
        else:
            st.info("🔒 管理员可添加地点")

    with col_list:
        st.subheader("📝 足迹清单")
        if locations:
            for idx, loc in enumerate(reversed(locations)):
                original_idx = len(locations) - 1 - idx
                with st.expander(f"📍 {loc['name']}"):
                    st.caption(f"{loc['note']} | {loc['user']}")
                    if is_admin:
                        if st.button("🗑️ 拔旗", key=f"del_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
        else:
            st.caption("暂无记录")
