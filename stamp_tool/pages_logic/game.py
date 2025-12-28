import streamlit as st
import boto3
import json
import os
import streamlit.components.v1 as components

# 排行榜文件
LEADERBOARD_FILE = "flappy_bird_leaderboard.json"

# ==========================================
# 1. 游戏 HTML 核心 (自动生成内容)
# ==========================================
GAME_HTML_CONTENT = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { margin: 0; padding: 0; background-color: transparent; font-family: 'Arial', sans-serif; overflow: hidden; display: flex; justify-content: center; align-items: center; height: 100vh; }
        canvas { display: block; background-color: #70c5ce; border-radius: 8px; border: 4px solid #fff; box-shadow: 0 4px 10px rgba(0,0,0,0.5); }
        #overlay { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; color: white; display: none; text-shadow: 2px 2px 4px #000; z-index: 100; }
        button { padding: 12px 24px; font-size: 20px; cursor: pointer; background: #FF4B4B; border: none; color: white; border-radius: 30px; box-shadow: 0 4px #D33F3F; transition: all 0.1s; }
        button:active { transform: translateY(4px); box-shadow: 0 0 #D33F3F; }
        #loading { color: #888; position: absolute; top: 10px; left: 10px; font-size: 12px; }
    </style>
</head>
<body>
    <div id="loading">Game Ready</div>
    <canvas id="gameCanvas" width="320" height="480"></canvas>
    <div id="overlay">
        <h1 style="font-size: 40px; margin-bottom: 10px;">Game Over</h1>
        <p style="font-size: 24px;">Score: <span id="scoreVal">0</span></p>
        <p style="font-size: 14px; color: #eee; margin-bottom: 20px;">(分数已自动上传)</p>
        <button onclick="resetGame()">再玩一次</button>
    </div>
    <script>
        function sendMessage(type, data) {
            var msg = { isStreamlitMessage: true, type: type };
            if (data) for (var k in data) msg[k] = data[k];
            window.parent.postMessage(msg, "*");
        }
        sendMessage("streamlit:setFrameHeight", { height: 550 });
        sendMessage("streamlit:componentReady", { apiVersion: 1 });
        function sendScoreToStreamlit(score) {
            sendMessage("streamlit:setComponentValue", { value: score });
        }

        var cvs = document.getElementById("gameCanvas");
        var ctx = cvs.getContext("2d");
        var overlay = document.getElementById("overlay");
        var scoreVal = document.getElementById("scoreVal");
        var frames = 0;
        var score = 0;
        var state = { current: 0, getReady: 0, game: 1, over: 2 };

        function triggerFlap() {
             switch(state.current){
                case state.getReady: state.current = state.game; break;
                case state.game: bird.flap(); break;
            }
        }
        cvs.addEventListener("click", triggerFlap);
        document.body.addEventListener("keydown", function(e){
            if(e.code === "Space") triggerFlap();
        });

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
                    ctx.fillStyle = "#2E8B57"; ctx.fillRect(p.x, 0, this.w, this.h + p.y); 
                    ctx.fillRect(p.x, bottomY, this.w, cvs.height - bottomY - 50);
                    ctx.fillStyle = "#3CB371"; ctx.fillRect(p.x-2, this.h + p.y - 20, this.w+4, 20); ctx.fillRect(p.x-2, bottomY, this.w+4, 20);
                }
            },
            update : function(){
                if(state.current !== state.game) return;
                if(frames % 100 == 0) this.position.push({ x : cvs.width, y : Math.floor(Math.random() * 200) - 100 });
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
                ctx.fillText("Click / Space to Fly", cvs.width/2, 200);
            }
            frames++; requestAnimationFrame(loop);
        }
        loop();
    </script>
</body>
</html>
"""

# ==========================================
# 2. Python 逻辑
# ==========================================
def ensure_component_files():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    component_dir = os.path.join(current_dir, "flappy_component")
    if not os.path.exists(component_dir):
        os.makedirs(component_dir)
    
    file_path = os.path.join(component_dir, "index.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(GAME_HTML_CONTENT)
    return component_dir

def page_game(user_info):
    st.header("🐦 像素鸟 (自动上传版)")
    st.caption(f"当前选手: {user_info['name']}")

    if "cloudflare" not in st.secrets:
        st.error("Secrets 配置缺失")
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

    def get_leaderboard():
        try:
            obj = s3.get_object(Bucket=bucket_name, Key=LEADERBOARD_FILE)
            return json.loads(obj['Body'].read().decode('utf-8'))
        except: return {}

    def update_score(username, score):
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

    component_path = ensure_component_files()

    col_game, col_rank = st.columns([2, 1])

    with col_game:
        game_score = components.declare_component("flappy_auto", path=component_path)(key="flappy_auto_game")

        if game_score is not None and isinstance(game_score, int):
            if game_score > 0:
                is_new, best = update_score(user_info['name'], game_score)
                st.divider()
                if is_new:
                    st.balloons()
                    st.success(f"🎉 破纪录！新高分: {best}")
                else:
                    st.info(f"📊 自动上传成功。本次: {game_score} (最高: {best})")
        
        if game_score is None:
            st.caption("💻 电脑按空格 | 📱 手机点屏幕")

    with col_rank:
        st.subheader("🏆 排行榜")
        data = get_leaderboard()
        if data:
            sorted_rank = sorted(data.items(), key=lambda x: x[1], reverse=True)
            for idx, (name, score) in enumerate(sorted_rank):
                bg = "#E0F7FA" if name == user_info['name'] else "#f0f2f6"
                st.markdown(f"""<div style="background:{bg}; padding:10px; border-radius:8px; margin-bottom:5px; display:flex; justify-content:space-between;"><b>{idx+1}. {name}</b><span>{score}</span></div>""", unsafe_allow_html=True)
        else:
            st.info("暂无记录")
