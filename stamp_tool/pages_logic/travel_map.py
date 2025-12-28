import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🌍 我们的足迹 (3D版)")
    st.caption(f"当前旅行家: {user_info['name']} | 俯瞰我们打下的江山")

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
        new_loc = {
            "name": name,
            "lat": float(lat),
            "lon": float(lon),
            "note": note,
            "user": user_info['name']
        }
        data.append(new_loc)
        try:
            s3.put_object(
                Bucket=bucket_name, Key=MAP_FILE,
                Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                ContentType='application/json'
            )
            return True
        except Exception as e:
            st.error(f"保存失败: {e}")
            return False

    def delete_location(index):
        data = get_locations()
        if 0 <= index < len(data):
            data.pop(index)
            s3.put_object(
                Bucket=bucket_name, Key=MAP_FILE,
                Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                ContentType='application/json'
            )
            return True
        return False

    # --- 2. 3D 地图展示区 (修复了黑屏问题) ---
    locations = get_locations()
    df = pd.DataFrame(locations) if locations else pd.DataFrame(columns=["name", "lat", "lon", "note", "user"])

    # 视角设定 (聚焦中国)
    view_state = pdk.ViewState(
        latitude=35.0,
        longitude=105.0,
        zoom=3.5,
        pitch=50, 
        bearing=0
    )

    layers = []
    
    if not df.empty:
        column_layer = pdk.Layer(
            "ColumnLayer",
            data=df,
            get_position='[lon, lat]',
            get_elevation=50000,      
            radius=20000,             
            elevation_scale=1,
            get_fill_color=[255, 75, 75, 255], 
            pickable=True,
            auto_highlight=True,
        )
        layers.append(column_layer)

    # 🔥 关键修改在这里！🔥
    # 之前是 "mapbox://styles/mapbox/light-v9" (这需要密码)
    # 现在改为 "light" (这是 Streamlit 免费提供的)
    # 或者改为 None (使用默认深色底图)
    
    st.pydeck_chart(pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="light",  # 👈 改成了 "light"，不会黑屏了
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"}
    ))

    if df.empty:
        st.info("👆 地图加载成功！快在左下方添加第一个坐标吧！")
    else:
        st.success(f"🚩 已点亮 **{len(locations)}** 个城市！(按住右键可旋转地图)")

    st.divider()

    # --- 3. 管理区 (逻辑不变) ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    # 👉 左边：添加区
    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 3D 插旗")
                st.markdown("<small>右键地图获取 (纬度, 经度)</small>", unsafe_allow_html=True)
                
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点名称", placeholder="例如: 杭州")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度 (Lat)", format="%.4f", value=30.2748)
                    with c2: lon = st.number_input("经度 (Lon)", format="%.4f", value=120.1550)
                    loc_note = st.text_input("备注", placeholder="西湖边散步")
                    
                    if st.form_submit_button("📍 立柱打卡", use_container_width=True):
                        if loc_name:
                            if add_location(loc_name, lat, lon, loc_note):
                                st.success(f"已插旗: {loc_name}")
                                st.rerun()
                        else:
                            st.warning("请填写名称")
        else:
            st.info("🔒 只有管理员可以添加新地点。")

    # 👉 右边：列表区
    with col_list:
        st.subheader("📝 足迹清单")
        if locations:
            for idx, loc in enumerate(reversed(locations)):
                original_idx = len(locations) - 1 - idx
                with st.expander(f"📍 {loc['name']}"):
                    st.caption(f"备注: {loc['note']} | 记录人: {loc['user']}")
                    if is_admin:
                        if st.button("🗑️ 拔旗", key=f"del_map_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
        else:
            st.caption("暂无记录")
