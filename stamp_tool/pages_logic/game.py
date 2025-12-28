import streamlit as st
import boto3
import json
import random
import time

# 排行榜文件
LEADERBOARD_FILE = "slots_leaderboard.json"

# ==========================================
# 💎 游戏核心配置
# ==========================================
# 图标池：越靠后的越稀有，分数越高
ITEMS = ["🍎", "🍋", "🍒", "⭐", "💎", "👑"]
SCORES = {
    "🍎": 10,  # 苹果: 10分
    "🍋": 20,  # 柠檬: 20分
    "🍒": 50,  # 樱桃: 50分
    "⭐": 100, # 星星: 100分
    "💎": 500, # 钻石: 500分
    "👑": 1000 # 皇冠: 1000分 (大奖)
}

def page_game(user_info):
    st.header("🎰 幸运老虎机 (原生版)")
    st.caption(f"当前玩家: {user_info['name']} | 纯运气游戏，自动记录最高分！")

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
            return json.loads(obj['Body'].read().decode('utf-8'))
        except: return {}

    def update_score(username, score):
        # 老虎机是累积积分制？还是单次最高分？
        # 这里我们做成：记录单次赢得的最大金额 (High Score)
        data = get_leaderboard()
        current_best = data.get(username, 0)
        
        if score > current_best:
            data[username] = score
            try:
                s3.put_object(
                    Bucket=bucket_name, Key=LEADERBOARD_FILE,
                    Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                    ContentType='application/json'
                )
                return True, score
            except: return False, current_best
        return False, current_best

    # --- 2. 游戏界面 ---
    
    col_game, col_rank = st.columns([1.5, 1])

    with col_game:
        with st.container(border=True):
            st.markdown("### 🕹️ 点击启动")
            
            # 使用3个空的占位符来显示滚轮
            c1, c2, c3 = st.columns(3)
            with c1: slot1 = st.empty()
            with c2: slot2 = st.empty()
            with c3: slot3 = st.empty()
            
            # 默认显示
            slot1.markdown("<h1 style='text-align: center;'>❓</h1>", unsafe_allow_html=True)
            slot2.markdown("<h1 style='text-align: center;'>❓</h1>", unsafe_allow_html=True)
            slot3.markdown("<h1 style='text-align: center;'>❓</h1>", unsafe_allow_html=True)

            # 启动按钮
            if st.button("🚀 搏一搏 (Start)", type="primary", use_container_width=True):
                # 动画效果：假装在滚动
                for _ in range(5):
                    slot1.markdown(f"<h1 style='text-align: center;'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
                    slot2.markdown(f"<h1 style='text-align: center;'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
                    slot3.markdown(f"<h1 style='text-align: center;'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
                    time.sleep(0.1)
                
                # 生成最终结果 (加权随机，让大奖难一点)
                # 权重: 苹果(40%), 柠檬(30%), 樱桃(15%), 星星(10%), 钻石(4%), 皇冠(1%)
                weights = [40, 30, 15, 10, 4, 1]
                
                res1 = random.choices(ITEMS, weights=weights, k=1)[0]
                res2 = random.choices(ITEMS, weights=weights, k=1)[0]
                res3 = random.choices(ITEMS, weights=weights, k=1)[0]
                
                # 显示最终结果
                slot1.markdown(f"<h1 style='text-align: center;'>{res1}</h1>", unsafe_allow_html=True)
                slot2.markdown(f"<h1 style='text-align: center;'>{res2}</h1>", unsafe_allow_html=True)
                slot3.markdown(f"<h1 style='text-align: center;'>{res3}</h1>", unsafe_allow_html=True)
                
                # 结算逻辑
                final_score = 0
                msg = ""
                
                # 情况A: 三个一样 (大奖)
                if res1 == res2 == res3:
                    final_score = SCORES[res1] * 10 # 翻10倍
                    msg = f"🎉 **天选之子！** 3个 {res1} 连线！得分: {final_score}"
                    st.balloons()
                    
                # 情况B: 两个一样 (小奖)
                elif res1 == res2 or res2 == res3 or res1 == res3:
                    # 找出是哪个重复了
                    target = res1 if res1 == res2 else res3
                    final_score = SCORES[target] * 2 # 翻2倍
                    msg = f"✨ **运气不错！** 2个 {target} 连线！得分: {final_score}"
                
                else:
                    msg = "💨 **遗憾错过...** 再试一次吧！"

                st.divider()
                if final_score > 0:
                    st.success(msg)
                    # 🔥 自动上传分数 🔥
                    is_new, best = update_score(user_info['name'], final_score)
                    if is_new:
                        st.toast(f"破纪录了！新高分: {best}", icon="🏆")
                    else:
                        st.caption(f"本次得分: {final_score} (你的历史最高: {best})")
                else:
                    st.warning(msg)

    # --- 3. 排行榜 ---
    with col_rank:
        st.subheader("🏆 欧皇排行榜")
        st.caption("比比谁的手气最旺")
        
        data = get_leaderboard()
        if data:
            # 排序
            sorted_rank = sorted(data.items(), key=lambda item: item[1], reverse=True)
            
            for idx, (name, score) in enumerate(sorted_rank):
                rank_num = idx + 1
                medal = "💎"
                if rank_num == 1: medal = "🥇"
                elif rank_num == 2: medal = "🥈"
                elif rank_num == 3: medal = "🥉"
                
                bg = "#f0f2f6"
                if name == user_info['name']: bg = "#FFF0F5" # 粉色高亮

                st.markdown(f"""
                <div style="background-color:{bg}; padding:10px; border-radius:8px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-weight:bold;">{medal} {rank_num}. {name}</span>
                    <span style="color:#FF4B4B; font-weight:bold;">{score} 分</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("还没有人中奖，快来拿第一！")
            
    st.divider()
    st.markdown("""
    **💰 赔率表：**
    * 3个 👑 = **10,000分** (究极大奖)
    * 3个 💎 = **5,000分**
    * 3个 🍎 = **100分**
    * 2个 相同 = 对应基础分 x2
    """)
