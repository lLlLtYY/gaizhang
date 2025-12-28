import streamlit as st
import boto3
import json
import pandas as pd
import pydeck as pdk

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🇨🇳 我们的足迹 (平面插旗版)")
    st.caption(f"当前旅行家: {user_info['name']} | 🚩 2D 视图，清晰直观")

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

    # --- 2. 地图展示区 ---
    locations = get_locations()
    
    if not locations:
        df = pd.DataFrame([{"name": "北京 (演示)", "lat": 39.9042, "lon": 116.4074, "note": "请添加数据", "user": "System"}])
        is_demo = True
    else:
        df = pd.DataFrame(locations)
        is_demo = False

    # 🔥 关键步骤：给每一行数据加一个 icon 列，内容就是红旗 Emoji
    df["icon_emoji"] = "🚩"

    # 🌟 图层 1: 旗子层 (TextLayer)
    # 相比图片，Emoji 不需要下载，显示 100% 稳定
    flag_layer = pdk.Layer(
        "TextLayer",
        data=df,
        get_position='[lon, lat]',
        get_text='icon_emoji',    # 显示红旗
        get_size=45,              # 大小设置大一点
        get_color=[255, 255, 255],
        # 调整对齐，让旗杆底部对准坐标点
        get_alignment_baseline='"bottom"', 
        get_text_anchor='"start"',
        pickable=True,
        # 强制允许重叠，防止旗子太密集时不显示
        character_set="auto",
        font_settings={"sdf": True}, # 字体平滑
    )

    # 🌟 图层 2: 地名层 (显示在旗子旁边)
    text_layer = pdk.Layer(
        "TextLayer",
        data=df,
        get_position='[lon, lat]',
        get_text='name',          # 显示地名
        get_size=16,
        get_color=[0, 0, 0, 200], # 黑色文字，带一点透明
        get_alignment_baseline='"top"', # 显示在旗子下方
        get_text_anchor='"middle"',
        pickable=False,
    )

    # 2D 视角设定 (中国中心)
    view_state = pdk.ViewState(
        latitude=36.0,
        longitude=105.0,
        zoom=3.5,
        pitch=0,    # 0度 = 纯平面
        bearing=0
    )

    # 渲染地图
    st.pydeck_chart(pdk.Deck(
        layers=[flag_layer, text_layer], # 叠加旗子和文字
        initial_view_state=view_state,
        map_style="light",  # 浅色底图，干净清爽
        tooltip={"text": "{name}\n📌 {note}\n👤 {user}"}
    ))

    if is_demo:
        st.info("👆 当前为演示数据。快在下方添加你的第一个插旗点！")
    else:
        st.success(f"🚩 已插旗 **{len(locations)}** 处！")

    st.divider()

    # --- 3. 管理区 ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 插旗")
                st.markdown("<small>右键地图获取 (纬度, 经度)</small>", unsafe_allow_html=True)
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点", placeholder="例如: 广州")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度", format="%.4f", value=23.1291)
                    with c2: lon = st.number_input("经度", format="%.4f", value=113.2644)
                    loc_note = st.text_input("备注", placeholder="早茶")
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
                with st.expander(f"🚩 {loc['name']}"):
                    st.caption(f"{loc['note']} | {loc['user']}")
                    st.markdown(f"<small style='color:grey'>{loc['lat']}, {loc['lon']}</small>", unsafe_allow_html=True)
                    if is_admin:
                        if st.button("🗑️ 拔旗", key=f"del_{original_idx}"):
                            delete_location(original_idx)
                            st.rerun()
        else:
            st.caption("暂无记录")
