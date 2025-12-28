import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🌍 我们的足迹 (卫星地球版)")
    st.caption(f"当前旅行家: {user_info['name']} | 从太空俯瞰我们的旅程")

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

    # --- 2. 3D 地球仪展示区 ---
    locations = get_locations()
    df = pd.DataFrame(locations) if locations else pd.DataFrame(columns=["name", "lat", "lon", "note", "user"])

    # 🌟 核心修改 1: 创建卫星图层 (TileLayer)
    # 使用 Esri 的免费卫星影像，不用 Mapbox Token 也能看真实地貌
    satellite_layer = pdk.Layer(
        "TileLayer",
        data="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        id="satellite-layer",
    )

    # 🌟 核心修改 2: 标记层 (ScatterplotLayer)
    # 不用柱子了，改用贴在地球表面的发光红点
    scatter_layer = pdk.Layer(
        "ScatterplotLayer",
        data=df,
        get_position='[lon, lat]',
        get_radius=100000,          # 半径 (米)，调大一点以便在太空也能看见
        get_fill_color=[255, 50, 50, 200], # 半透明红
        get_line_color=[255, 255, 255, 255], # 白色描边
        pickable=True,
        auto_highlight=True,
    )

    # 🌟 核心修改 3: 地球视角 (GlobeView)
    # 这就是让地图变圆的关键！
    view_state = pdk.ViewState(
        latitude=30.0,
        longitude=110.0,
        zoom=1.5,     # 缩放要小，才能看到整个地球
        pitch=0,
        bearing=0
    )

    st.pydeck_chart(pdk.Deck(
        # 必须声明 views=[pdk.View(type="_GlobeView")] 才能变成球体
        views=[pdk.View(type="_GlobeView", controller=True)], 
        layers=[satellite_layer, scatter_layer], # 先画卫星图，再画红点
        initial_view_state=view_state,
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"},
        map_provider=None, # 禁用默认底图，完全使用我们的卫星图层
    ))

    if df.empty:
        st.info("👆 一个孤独的蓝色星球... 快去添加第一个坐标！")
    else:
        st.success(f"🚩 已在地球上点亮 **{len(locations)}** 个坐标！(鼠标拖动可旋转地球)")

    st.divider()

    # --- 3. 管理区 ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 卫星定位")
                st.markdown("<small>右键地图获取 (纬度, 经度)</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点", placeholder="例如: 杭州")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度", format="%.4f", value=30.2748)
                    with c2: lon = st.number_input("经度", format="%.4f", value=120.1550)
                    loc_note = st.text_input("备注", placeholder="西湖")
                    if st.form_submit_button("📍 标记", use_container_width=True):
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
                        if st.button("🗑️ 删除", key=f"del_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
