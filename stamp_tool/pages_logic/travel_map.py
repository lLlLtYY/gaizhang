import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

# 🇨🇳 中国地图数据
CHINA_GEOJSON_URL = "https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json"
# 🚩 红旗图片的在线地址 (更稳定，比 Emoji 靠谱)
FLAG_ICON_URL = "https://img.icons8.com/fluency/96/flag.png"

def page_travel_map(user_info):
    st.header("🇨🇳 我们的足迹 (3D 插旗版)")
    st.caption(f"当前旅行家: {user_info['name']} | 🚩 真正立体的红旗")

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
        # 演示数据
        df = pd.DataFrame([{"name": "北京 (演示)", "lat": 39.9042, "lon": 116.4074, "note": "请添加足迹", "user": "System"}])
        is_demo = True
    else:
        df = pd.DataFrame(locations)
        is_demo = False

    # 🌟 修复核心：配置图标数据
    # 我们不直接显示 Emoji，而是告诉 PyDeck 去加载这张图片
    if not df.empty:
        df["icon_data"] = None
        for i in df.index:
            df.at[i, "icon_data"] = {
                "url": FLAG_ICON_URL,
                "width": 128,
                "height": 128,
                "anchorY": 128, # 让图片的底部对准坐标点 (像插旗一样)
            }

    # 🌟 图层 1: 中国底座 (厚度 20km，不要太厚，以免挡住旗子)
    china_layer = pdk.Layer(
        "GeoJsonLayer",
        data=CHINA_GEOJSON_URL,
        opacity=0.9,
        stroked=True,
        filled=True,
        extruded=True,
        wireframe=True,
        get_elevation=20000, # 降低底座高度到 20km
        get_fill_color=[30, 41, 59],
        get_line_color=[100, 100, 100],
        pickable=True,
    )

    # 🌟 图层 2: 图标层 (IconLayer) - 这比 TextLayer 稳定得多
    icon_layer = pdk.Layer(
        "IconLayer",
        data=df,
        get_icon="icon_data",
        get_size=4, # 图标大小
        size_scale=10000, # 缩放比例
        # 🔥 关键：位置 [经度, 纬度, 高度]
        # 高度设为 30000 (30km)，比底座(20km)高，确保旗子浮在上面
        get_position='[lon, lat, 30000]', 
        pickable=True,
        billboard=True, # 始终面向屏幕
    )

    # 视角设定
    view_state = pdk.ViewState(
        latitude=34.0,
        longitude=105.0,
        zoom=3.5,
        pitch=50, 
        bearing=0
    )

    st.pydeck_chart(pdk.Deck(
        layers=[china_layer, icon_layer], 
        initial_view_state=view_state,
        map_style="dark", # 🔥 使用 dark 风格底图，防止背景全黑
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"}
    ))

    if is_demo:
        st.info("👆 演示模式。请在下方添加你的真实坐标！")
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
                st.markdown("<small>右键地图获取 (纬度, 经度)</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("城市名", placeholder="例如: 长春")
                    c1, c2 = st.columns(2)
                    # ⚠️ 注意：这里的默认值是 长沙 的坐标
                    # 如果你要加长春，记得改成 43.8171, 125.3235
                    with c1: lat = st.number_input("纬度 (Lat)", format="%.4f", value=28.2282)
                    with c2: lon = st.number_input("经度 (Lon)", format="%.4f", value=112.9388)
                    loc_note = st.text_input("备注", placeholder="打卡纪念")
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
                    st.write(f"坐标: {loc['lat']}, {loc['lon']}") # 方便检查坐标对不对
                    if is_admin:
                        if st.button("🗑️ 拔旗", key=f"del_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
        else:
            st.caption("暂无记录")
