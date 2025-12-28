import streamlit as st
import boto3
import json
import os
import streamlit.components.v1 as components

# 排行榜文件
LEADERBOARD_FILE = "flappy_bird_leaderboard.json"

def page_game(user_info):
    st.header("🐦 像素鸟 (自动计分版)")
    st.caption(f"当前选手: {user_info['name']} | 游戏结束自动上传战绩，严禁作弊！🚫")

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

    # --- 1. 排行榜逻辑 ---
    def get_leaderboard():
        try:
            obj = s3.get_object(Bucket=bucket_name, Key=LEADERBOARD_FILE)
            data = json.loads(obj['Body'].read().decode('utf-8'))
            return data
        except Exception:
            return {}

    def update_score(username, score):
        data = get_leaderboard()
        current_best = data.get(username, 0)
        
        # 只有打破记录才保存
        if score > current_best:
            data[username] = score
            try:
                s3.put_object(
                    Bucket=bucket_name,
                    Key=LEADERBOARD_FILE,
                    Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                    ContentType='application/json'
                )
                return True, score # 破纪录了
            except Exception as e:
                st.error(f"保存失败: {e}")
                return False, current_best
        return False, current_best

    # --- 2. 加载自定义游戏组件 ---
    
    # 这一步是关键：告诉 Streamlit 去哪里找我们刚才写的 index.html
    # 获取当前文件所在的目录 (pages_logic)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 拼接出 index.html 的完整路径
    component_path = os.path.join(current_dir, "flappy_game")

    col_game, col_rank = st.columns([2, 1])

    with col_game:
        with st.container(border=True):
            # 🔥 调用自定义组件 🔥
            # 这行代码会渲染 HTML，并且当游戏结束时，
            # game_score 变量会自动变成 JS 传回来的分数！
            game_score = components.declare_component(
                "flappy_bird",
                path=component_path
            )(key="flappy_game_canvas")

            # --- 3. 自动处理分数 ---
            # 如果 game_score 有值 (说明游戏结束了) 且不为 None
            if game_score is not None and isinstance(game_score, int):
                st.divider()
                st.write(f"📊 本局得分检测: **{game_score}**")
                
                # 只有分数大于0才处理
                if game_score > 0:
                    is_new, best = update_score(user_info['name'], game_score)
                    if is_new:
                        st.balloons()
                        st.success(f"🎉 破纪录啦！！新纪录: {best} 分")
                    else:
                        st.info(f"未破纪录。你的最高分依然是: {best} 分")
            
            elif game_score is None:
                st.caption("👈 电脑端按鼠标，手机端点屏幕起飞")

    # --- 4. 排行榜 (实时刷新) ---
    with col_rank:
        st.subheader("🏆 飞行大师榜")
        leaderboard_data = get_leaderboard()
        
        if leaderboard_data:
            sorted_rank = sorted(leaderboard_data.items(), key=lambda item: item[1], reverse=True)
            for idx, (name, score) in enumerate(sorted_rank):
                rank_num = idx + 1
                medal = "🕊️"
                if rank_num == 1: medal = "🥇"
                elif rank_num == 2: medal = "🥈"
                elif rank_num == 3: medal = "🥉"
                
                bg = "#f0f2f6"
                if name == user_info['name']: bg = "#E0F7FA"

                st.markdown(f"""
                <div style="background-color:{bg}; padding:10px; border-radius:8px; margin-bottom:8px; display:flex; justify-content:space-between;">
                    <span style="font-weight:bold;">{medal} {rank_num}. {name}</span>
                    <span style="color:#2E8B57; font-weight:bold;">{score}</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("等你来拿一血！")
