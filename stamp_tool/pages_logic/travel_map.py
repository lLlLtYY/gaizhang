import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

# 🇨🇳 中国地图 GeoJSON 数据源
CHINA_GEOJSON_URL = "https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json"

def page_travel_map(user_info):
    st.header("🇨🇳 我们的足迹")
    st.caption(f"当前旅行家: {user_info['name']} | 🚩 插旗占领每一座城市")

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
    
    if not locations:
        df = pd.DataFrame([{"name": "北京 (演示)", "lat": 39.9042, "lon": 116.4074, "note": "请添加足迹", "user": "System"}])
        is_demo = True
    else:
        df = pd.DataFrame(locations)
        is_demo = False
        
    # 🔥 关键修改：给数据加一列 icon，统一为红旗
    # 你也可以根据不同情况换成别的，比如 "📍", "🏡", "🌟"
    df["icon"] = "🚩"

    # 🌟 图层 1: 中国底座 (保持不变，厚度 50km)
    china_layer = pdk.Layer(
        "GeoJsonLayer",
        data=CHINA_GEOJSON_URL,
        opacity=0.9,
        stroked=True,
        filled=True,
        extruded=True,      # 3D 挤压
        wireframe=True,
        get_elevation=50000,# 地图厚度 50km
        get_fill_color=[30, 41, 59],
        get_line_color=[200, 200, 200],
        pickable=True,
    )

    # 🌟 图层 2: 旗子层 (TextLayer)
    # 我们用 TextLayer 渲染 Emoji，并把它放在底座之上
    flag_layer = pdk.Layer(
        "TextLayer",
        data=df,
        # 🔥 坐标 [经度, 纬度, 高度]
        # 高度设为 60000 (60km)，比地图厚度(50km)稍微高一点点，这样旗子就像插在表面一样
        get_position='[lon, lat, 60000]', 
        get_text='icon',      # 显示的内容是 icon 列 ("🚩")
        get_size=40,            # 旗子大小
        get_color=[255, 255, 255], # 这里的颜色通常不影响 Emoji 的原色
        get_angle=0,
        get_text_anchor='"middle"',
        get_alignment_baseline='"bottom"', # 让旗杆底部对准坐标点
        billboard=True,         # 🔥 关键：让旗子永远面向屏幕 (2D效果)，不会躺在地上
        pickable=True,
    )
    
    # 🌟 图层 3: 地名标签 (可选，让它显示在旗子上方)
    label_layer = pdk.Layer(
        "TextLayer",
        data=df,
        get_position='[lon, lat, 75000]', # 比旗子再高一点
        get_text='name',
        get_size=15,
        get_color=[255, 255, 255],
        get_text_anchor='"middle"',
        get_alignment_baseline='"bottom"',
        billboard=True,
    )

    # 视角设定
    view_state = pdk.ViewState(
        latitude=34.0,
        longitude=105.0,
        zoom=3.2,
        pitch=45, 
        bearing=0
    )

    st.pydeck_chart(pdk.Deck(
        layers=[china_layer, flag_layer, label_layer], # 叠加三层：底座、旗子、地名
        initial_view_state=view_state,
        map_style=None,
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"}
    ))

    if is_demo:
        st.info("👆 演示模式。快添加你的第一个真实坐标，插上属于你的旗帜！")
    else:
        st.success(f"🚩 已插旗 **{len(locations)}** 处！")

    st.divider()

    # --- 3. 管理区 ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 插旗行动")
                st.markdown("<small>右键地图获取坐标</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("城市名", placeholder="例如: 长沙")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度", format="%.4f", value=28.2282)
                    with c2: lon = st.number_input("经度", format="%.4f", value=112.9388)
                    loc_note = st.text_input("备注", placeholder="茶颜悦色")
                    if st.form_submit_button("🚩 插旗", use_container_width=True):
                        if loc_name:
                            add_location(loc_name, lat, lon, loc_note)
                            st.rerun()
        else:
            st.info("🔒 只有管理员可以插旗")

    with col_list:
        st.subheader("📝 清单")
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
