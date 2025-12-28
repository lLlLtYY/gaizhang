import streamlit as st
import boto3
import json
import streamlit.components.v1 as components

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🌍 我们的足迹 (极客地球版)")
    st.caption(f"当前旅行家: {user_info['name']} | HTML5 渲染，丝滑流畅 🚀")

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

    # --- 2. 核心：生成 HTML 代码 ---
    locations = get_locations()
    
    # 把 Python 数据转换成 JSON 字符串，嵌入到 HTML 里
    locations_json = json.dumps(locations, ensure_ascii=False)

    # 🌟 这里的 HTML 代码使用了 Globe.gl 库
    # 它会自动加载地球贴图，不需要任何 API Token，绝对稳定！
    GLOBE_HTML = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <style> body {{ margin: 0; }} </style>
      <script src="//unpkg.com/globe.gl"></script>
    </head>
    <body>
      <div id="globeViz"></div>
      <script>
        // 1. 获取 Python 传过来的数据
        const myData = {locations_json};

        // 2. 初始化地球仪
        const world = Globe()
          (document.getElementById('globeViz'))
          
          // --- 外观设置 ---
          .globeImageUrl('//unpkg.com/three-globe/example/img/earth-blue-marble.jpg') // 卫星贴图
          .bumpImageUrl('//unpkg.com/three-globe/example/img/earth-topology.png')     // 地形凹凸感
          .backgroundImageUrl('//unpkg.com/three-globe/example/img/night-sky.png')    // 星空背景
          .width(window.innerWidth)
          .height(500) // 高度固定 500
          
          // --- 标记点设置 ---
          .pointsData(myData)
          .pointLat('lat')
          .pointLng('lon')
          .pointColor(() => 'red')        // 红点
          .pointAltitude(0.05)            // 稍微悬浮在地面上
          .pointRadius(0.5)               // 点的大小
          
          // --- 标签设置 (文字) ---
          .labelsData(myData)
          .labelLat('lat')
          .labelLng('lon')
          .labelText(d => d.name)
          .labelSize(1.5)
          .labelDotRadius(0.5)
          .labelColor(() => 'white')      // 文字颜色
          .labelResolution(2);            // 文字清晰度

        // 3. 设置自动旋转
        world.controls().autoRotate = true;
        world.controls().autoRotateSpeed = 0.5; // 旋转速度

        // 4. 视角聚焦中国 (稍微俯视)
        world.pointOfView({{ lat: 35.0, lng: 105.0, altitude: 1.8 }}, 1000);
      </script>
    </body>
    </html>
    """

    # 渲染 HTML 组件
    # scrolling=False 防止出现滚动条
    with st.container(border=True):
        components.html(GLOBE_HTML, height=520, scrolling=False)

    if not locations:
        st.info("👆 地球现在是空的，快去添加你的第一个坐标！")
    else:
        st.success(f"🚩 地球上已有 **{len(locations)}** 个足迹！(支持鼠标拖拽、滚轮缩放)")

    st.divider()

    # --- 3. 管理区 (Python 负责逻辑，HTML 负责展示) ---
    is_admin = (user_info["role"] == "admin")
    col_add, col_list = st.columns([1, 1.5])

    with col_add:
        if is_admin:
            with st.container(border=True):
                st.subheader("➕ 3D 定位")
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
        else:
            st.caption("暂无记录")
