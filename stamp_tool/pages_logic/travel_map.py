import streamlit as st
import boto3
import json
import pandas as pd

# 数据文件名
MAP_FILE = "travel_footprints.json"

def page_travel_map(user_info):
    st.header("🌍 我们的足迹地图")
    st.caption(f"当前旅行家: {user_info['name']} | 点亮地图上的每一个角落")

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
            return json.loads(obj['Body'].read().decode('utf-8'))
        except: return []

    def add_location(name, lat, lon, note):
        data = get_locations()
        new_loc = {
            "name": name,
            "lat": float(lat), # st.map 需要 float 类型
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
            deleted = data.pop(index)
            s3.put_object(
                Bucket=bucket_name, Key=MAP_FILE,
                Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                ContentType='application/json'
            )
            return True
        return False

    # --- 2. 地图展示区 ---
    locations = get_locations()
    
    if locations:
        # 转换为 Pandas DataFrame，这是 st.map 要求的格式
        df = pd.DataFrame(locations)
        
        # 显示地图
        # size 参数控制点的大小，color 控制颜色 (Streamlit 新版支持)
        st.map(df, latitude='lat', longitude='lon', size=20, color='#FF4B4B')
        
        # 显示去过的地方统计
        st.info(f"🚩 我们已经点亮了 **{len(locations)}** 个地方！")
    else:
        st.map(latitude=[], longitude=[]) # 空地图
        st.info("地图空空如也，快去添加第一个足迹吧！")

    st.divider()

    # --- 3. 添加/管理区 (仅限登录用户) ---
    if user_info["role"] != "guest":
        col_add, col_list = st.columns([1, 1.5])

        # 👉 左边：添加新地点
        with col_add:
            with st.container(border=True):
                st.subheader("➕ 点亮新坐标")
                st.markdown("""
                <small>💡 <b>如何获取经纬度？</b><br>
                打开 <a href="https://www.google.com/maps" target="_blank">Google Maps</a> 或 高德地图网页版，
                <b>右键点击</b>你想去的地方，第一行显示的数字就是 (纬度, 经度)。
                <br>例如: 35.689, 139.691 (东京)</small>
                """, unsafe_allow_html=True)
                
                with st.form("add_loc_form"):
                    loc_name = st.text_input("地点名称", placeholder="例如: 迪士尼乐园")
                    c1, c2 = st.columns(2)
                    with c1: lat = st.number_input("纬度 (Latitude)", format="%.4f", value=39.9042)
                    with c2: lon = st.number_input("经度 (Longitude)", format="%.4f", value=116.4074)
                    loc_note = st.text_input("备注/回忆", placeholder="2023年跨年去的地方")
                    
                    if st.form_submit_button("📍 确认打卡", use_container_width=True):
                        if loc_name:
                            if add_location(loc_name, lat, lon, loc_note):
                                st.success(f"已点亮: {loc_name}")
                                st.rerun()
                        else:
                            st.warning("请填写地点名称")

        # 👉 右边：足迹列表 (带删除功能)
        with col_list:
            st.subheader("📝 足迹清单")
            if locations:
                for idx, loc in enumerate(reversed(locations)):
                    # 计算原始索引 (因为我们是倒序显示的)
                    original_idx = len(locations) - 1 - idx
                    
                    with st.expander(f"📍 {loc['name']} ({loc['note']})"):
                        st.write(f"经纬度: {loc['lat']}, {loc['lon']}")
                        st.write(f"打卡人: {loc['user']}")
                        
                        # 只有管理员或自己能删
                        if user_info['role'] == 'admin' or user_info['name'] == loc['user']:
                            if st.button("🗑️ 删除此足迹", key=f"del_map_{original_idx}"):
                                delete_location(original_idx)
                                st.rerun()
            else:
                st.caption("暂无记录")
    else:
        st.warning("登录后才能添加足迹哦~")
