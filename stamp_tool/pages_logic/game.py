import streamlit as st
import boto3
import json
import os
import streamlit.components.v1 as components

# 排行榜文件
LEADERBOARD_FILE = "flappy_bird_leaderboard.json"

# ==========================================
# 🎮 游戏核心代码 (自动嵌入版)
# ==========================================
# 我们把 HTML 直接写在 Python 里，由 Python 自动写入文件
# 这样就绝对不会出现文件放错地方的问题了！
GAME_HTML_CONTENT = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; padding: 0; background-color: transparent; font-family: 'Arial', sans-serif; overflow: hidden; }
        /* 强制画布背景色为蓝色，如果你看到蓝色说明加载成功了 */
        canvas { display: block; margin: 0 auto; background-color: #70c5ce; border-radius: 8px; border: 4px solid #fff; box-shadow: 0 4px 10px rgba(0,0,0,0.5); }
        #overlay { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; color: white; display: none; text-shadow: 2px 2px 4px #000; z-index: 100; }
        button { padding: 12px 24px; font-size: 20px; cursor: pointer; background: #FF4B4B; border: none; color: white; border-radius: 30px; box-shadow: 0 4px #D33F3F; transition: all 0.1s; }
        button:active { transform: translateY(4px); box-shadow: 0 0 #D33F3F; }
    </style>
</head>
<body>
    <canvas id="gameCanvas" width="320" height="480"></canvas>
    <div id="overlay">
        <h1 id="msg" style="font-size: 40px; margin-bottom: 10px;">Game Over</h1>
        <p style="font-size: 24px;">Score: <span id="scoreVal">0</span></p>
        <p style="font-size: 14px; color: #eee;">(分数已自动上传)</p>
        <button onclick="resetGame()">再玩一次</button>
    </div>

    <script>
        // --- 核心通信模块 (兼容性修复版) ---
        function sendMessage(type, data) {
            var msg = { isStreamlitMessage: true, type: type };
            if (data) {
                for (var k in data) { msg[k] = data[k]; }
            }
            window.parent.postMessage(msg, "*");
        }

        // 1. 强制设定高度 520px
        sendMessage("streamlit:setFrameHeight", { height: 520 });
        // 2. 通知准备就绪
        sendMessage("streamlit:componentReady", { apiVersion: 1 });

        // 发送分数
        function sendScoreToStreamlit(score) {
            sendMessage("streamlit:setComponentValue", { value: score });
        }

        // --- 游戏逻辑 ---
        var cvs = document.getElementById("gameCanvas");
        var ctx = cvs.getContext("2d");
        var overlay = document.getElementById("overlay");
        var scoreVal = document.getElementById("scoreVal");

        var frames = 0;
        var score = 0;
        var state = { current: 0, getReady: 0, game: 1, over: 2 };

        // 输入控制 (点击 或 空格)
        function triggerFlap() {
             switch(state.current){
                case state.getReady:
                    state.current = state.game;
                    break;
                case state.game:
                    bird.flap();
                    break;
            }
        }
        cvs.addEventListener("click", triggerFlap);
        document.body.addEventListener("keydown", function(e){
            if(e.code === "Space") triggerFlap();
        });

        // 绘图对象
        var bg = {
            draw : function(){
                ctx.fillStyle = "#70c5ce"; ctx.fillRect(0, 0, cvs.width, cvs.height);
                ctx.fillStyle = "#ded895"; ctx.fillRect(0, cvs.height - 50, cvs.width, 50);
                ctx.fillStyle = "#73bf2e"; ctx.fillRect(0, cvs.height - 40, cvs.width, 40);
            }
        }
        
        var bird = {
            x : 50, y : 150, radius : 12, speed : 0, gravity : 0.25, jump : 4.6,
            draw : function(){
                ctx.fillStyle = "#FFD700"; ctx.beginPath(); ctx.arc(this.x, this.y, this.radius, 0, Math.PI*2); ctx.fill();
                ctx.strokeStyle = "#FFF"; ctx.lineWidth = 2; ctx.stroke();
                ctx.fillStyle = "#000"; ctx.beginPath(); ctx.arc(this.x+6, this.y-4, 2, 0, Math.PI*2); ctx.fill();
            },
            flap : function(){ this.speed = -this.jump; },
            update : function(){
                if(state.current !== state.game) return;
                this.speed += this.gravity; this.y += this.speed;
                if(this.y + this.radius >= cvs.height - 50){
                    this.y = cvs.height - 50 - this.radius; state.current = state.over; showGameOver();
                }
            }
        }

        var pipes = {
            position : [], w : 50, h : 150, gap : 120, dx : 2,
            draw : function(){
                for(var i = 0; i < this.position.length; i++){
                    var p = this.position[i];
                    var bottomY = p.y + this.h + this.gap;
                    ctx.fillStyle = "#2E8B57";
                    ctx.fillRect(p.x, 0, this.w, this.h + p.y); 
                    ctx.fillRect(p.x, bottomY, this.w, cvs.height - bottomY - 50);
                    ctx.fillStyle = "#3CB371";
                    ctx.fillRect(p.x-2, this.h + p.y - 20, this.w+4, 20);
                    ctx.fillRect(p.x-2, bottomY, this.w+4, 20);
                }
            },
            update : function(){
                if(state.current !== state.game) return;
                if(frames % 100 == 0){
                    this.position.push({ x : cvs.width, y : Math.floor(Math.random() * 200) - 100 });
                }
                for(var i = 0; i < this.position.length; i++){
                    var p = this.position[i];
                    var bottomPipeY = p.y + this.h + this.gap;
                    if(bird.x + bird.radius > p.x && bird.x - bird.radius < p.x + this.w){
                        if(bird.y - bird.radius < p.y + this.h || bird.y + bird.radius > bottomPipeY){
                            state.current = state.over; showGameOver();
                        }
                    }
                    p.x -= this.dx;
                    if(p.x + this.w <= 0){
                        this.position.shift(); score += 1; scoreVal.innerText = score;
                    }
                }
            },
            reset : function(){ this.position = []; }
        }

        function drawScore(){
            ctx.fillStyle = "#FFF"; ctx.strokeStyle = "#000"; ctx.lineWidth = 2;
            ctx.font = "40px Arial"; ctx.textAlign = "center";
            if(state.current == state.game){
                ctx.fillText(score, cvs.width/2, 60); ctx.strokeText(score, cvs.width/2, 60);
            }
        }

        function showGameOver(){
            overlay.style.display = "block"; scoreVal.innerHTML = score;
            sendScoreToStreamlit(score);
        }

        window.resetGame = function(){
            bird.speed = 0; bird.y = 150; pipes.reset(); score = 0; frames = 0;
            state.current = state.getReady; overlay.style.display = "none";
            sendScoreToStreamlit(null);
        }

        function loop(){
            bg.draw(); pipes.draw(); pipes.update(); bird.draw(); bird.update(); drawScore();
            if(state.current == state.getReady){
                ctx.fillStyle = "#FFF"; ctx.font = "20px Arial"; ctx.textAlign = "center";
                ctx.fillText("Click or Space to Fly", cvs.width/2, 200);
            }
            frames++; requestAnimationFrame(loop);
        }
        loop();
    </script>
</body>
</html>
"""

def ensure_game_files_exist():
    """🔥 核心修复：自动检查并创建游戏文件"""
    # 1. 获取 pages_logic 文件夹路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 2. 目标文件夹: pages_logic/flappy_game
    game_dir = os.path.join(current_dir, "flappy_game")
    
    # 3. 如果文件夹不存在，创建它
    if not os.path.exists(game_dir):
        os.makedirs(game_dir)
        print(f"✅ 自动创建了文件夹: {game_dir}")
        
    # 4. 目标文件: index.html
    file_path = os.path.join(game_dir, "index.html")
    
    # 5. 始终强制写入最新的 HTML 代码 (防止代码旧或为空)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(GAME_HTML_CONTENT)
        
    return game_dir

def page_game(user_info):
    st.header("🐦 像素鸟 (自动计分版)")
    st.caption(f"当前选手: {user_info['name']} | 游戏结束自动上传战绩")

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
        if score > current_best:
            data[username] = score
            try:
                s3.put_object(
                    Bucket=bucket_name,
                    Key=LEADERBOARD_FILE,
                    Body=json.dumps(data, ensure_ascii=False).encode('utf-8'),
                    ContentType='application/json'
                )
                return True, score
            except Exception as e:
                st.error(f"保存失败: {e}")
                return False, current_best
        return False, current_best

    # --- 2. 自动修复并加载组件 ---
    
    # 🔥 这一步会帮你把文件建好，不用担心路径问题了
    component_path = ensure_game_files_exist()

    col_game, col_rank = st.columns([2, 1])

    with col_game:
        with st.container(border=True):
            # 加载游戏
            game_score = components.declare_component(
                "flappy_bird",
                path=component_path
            )(key="flappy_game_canvas")

            # --- 3. 自动处理分数 ---
            if game_score is not None and isinstance(game_score, int):
                st.divider()
                st.write(f"📊 本局得分检测: **{game_score}**")
                
                if game_score > 0:
                    is_new, best = update_score(user_info['name'], game_score)
                    if is_new:
                        st.balloons()
                        st.success(f"🎉 破纪录啦！！新纪录: {best} 分")
                    else:
                        st.info(f"未破纪录。你的最高分依然是: {best} 分")
            
            elif game_score is None:
                st.caption("👈 电脑端按空格或鼠标，手机端点屏幕起飞")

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
