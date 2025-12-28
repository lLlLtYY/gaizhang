import streamlit as st
import boto3
import json
import streamlit.components.v1 as components # 引入组件库

# 排行榜文件
LEADERBOARD_FILE = "flappy_bird_leaderboard.json"

def page_game(user_info):
    st.header("🐦 像素鸟 (Flappy Bird)")
    st.caption(f"当前挑战者: {user_info['name']} | 点击屏幕让小鸟飞起来！")

    # --- 0. 连接 R2 (用于存取排行榜) ---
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

    # --- 1. 排行榜核心逻辑 ---
    
    def get_leaderboard():
        """从 R2 读取排行榜"""
        try:
            obj = s3.get_object(Bucket=bucket_name, Key=LEADERBOARD_FILE)
            data = json.loads(obj['Body'].read().decode('utf-8'))
            return data
        except Exception:
            return {}

    def update_score(username, score):
        """更新最高分"""
        data = get_leaderboard()
        
        # 只有当新分数高于历史最高分时才更新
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

    # --- 2. 游戏核心代码 (HTML+JS) ---
    # 这一段是运行在浏览器里的，保证了游戏的流畅度
    game_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { margin: 0; padding: 0; display: flex; justify-content: center; align-items: center; background-color: #333; font-family: 'Arial', sans-serif; }
            canvas { border: 2px solid #555; display: block; background-color: #70c5ce; }
            #overlay { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; color: white; display: none; }
            button { padding: 10px 20px; font-size: 18px; cursor: pointer; background: #FF4B4B; border: none; color: white; border-radius: 5px; }
        </style>
    </head>
    <body>
        <canvas id="gameCanvas" width="320" height="480"></canvas>
        <div id="overlay">
            <h1 id="msg">Game Over</h1>
            <p>Score: <span id="scoreVal">0</span></p>
            <button onclick="resetGame()">再玩一次</button>
        </div>

        <script>
            const cvs = document.getElementById("gameCanvas");
            const ctx = cvs.getContext("2d");
            const overlay = document.getElementById("overlay");
            const msg = document.getElementById("msg");
            const scoreVal = document.getElementById("scoreVal");

            // 游戏变量
            let frames = 0;
            const DEGREE = Math.PI / 180;
            let score = 0;
            let state = { current: 0, getReady: 0, game: 1, over: 2 };

            // 控制
            cvs.addEventListener("click", function(evt){
                switch(state.current){
                    case state.getReady:
                        state.current = state.game;
                        break;
                    case state.game:
                        bird.flap();
                        break;
                    case state.over:
                        // 点击不重开，必须点按钮，防误触
                        break;
                }
            });

            // 对象：背景
            const bg = {
                draw : function(){
                    ctx.fillStyle = "#70c5ce";
                    ctx.fillRect(0, 0, cvs.width, cvs.height);
                    ctx.fillStyle = "#ded895"; // 地面
                    ctx.fillRect(0, cvs.height - 50, cvs.width, 50);
                }
            }

            // 对象：鸟
            const bird = {
                x : 50,
                y : 150,
                w : 25,
                h : 25,
                radius : 12,
                speed : 0,
                gravity : 0.25,
                jump : 4.6,
                
                draw : function(){
                    ctx.fillStyle = "#FFD700"; // 黄色小鸟
                    ctx.beginPath();
                    ctx.arc(this.x, this.y, this.radius, 0, Math.PI*2);
                    ctx.fill();
                    ctx.strokeStyle = "#FFF";
                    ctx.lineWidth = 2;
                    ctx.stroke();
                    // 眼睛
                    ctx.fillStyle = "#000";
                    ctx.beginPath();
                    ctx.arc(this.x+6, this.y-4, 2, 0, Math.PI*2);
                    ctx.fill();
                },
                
                flap : function(){
                    this.speed = -this.jump;
                },
                
                update : function(){
                    // 只有在游戏中才更新
                    if(state.current !== state.game) return;
                    
                    this.speed += this.gravity;
                    this.y += this.speed;
                    
                    // 碰撞检测：地面
                    if(this.y + this.radius >= cvs.height - 50){
                        this.y = cvs.height - 50 - this.radius;
                        state.current = state.over;
                        showGameOver();
                    }
                }
            }

            // 对象：柱子
            const pipes = {
                position : [],
                w : 40,
                h : 150, // 初始高度，会随机
                gap : 100, // 上下间隙
                dx : 2,
                
                draw : function(){
                    for(let i = 0; i < this.position.length; i++){
                        let p = this.position[i];
                        let topY = p.y;
                        let bottomY = p.y + this.h + this.gap;
                        
                        ctx.fillStyle = "#2E8B57"; // 绿色柱子
                        
                        // 上柱子
                        ctx.fillRect(p.x, 0, this.w, this.h + p.y); 
                        
                        // 下柱子
                        ctx.fillRect(p.x, bottomY, this.w, cvs.height - bottomY - 50);
                    }
                },
                
                update : function(){
                    if(state.current !== state.game) return;
                    
                    // 每100帧生成一个柱子
                    if(frames % 120 == 0){
                        this.position.push({
                            x : cvs.width,
                            y : Math.floor(Math.random() * 200) - 100 // 随机高度偏移
                        });
                    }
                    
                    for(let i = 0; i < this.position.length; i++){
                        let p = this.position[i];
                        
                        let bottomPipeY = p.y + this.h + this.gap;
                        
                        // 碰撞检测
                        // 鸟在柱子x范围内
                        if(bird.x + bird.radius > p.x && bird.x - bird.radius < p.x + this.w){
                            // 鸟撞到上柱子 或 撞到下柱子
                            if(bird.y - bird.radius < p.y + this.h || bird.y + bird.radius > bottomPipeY){
                                state.current = state.over;
                                showGameOver();
                            }
                        }
                        
                        // 移动柱子
                        p.x -= this.dx;
                        
                        // 移除超出屏幕的柱子
                        if(p.x + this.w <= 0){
                            this.position.shift();
                            score += 1; // 得分
                            scoreVal.innerText = score;
                            // 增加难度：每过5个柱子加速一点点（可选）
                        }
                    }
                },
                
                reset : function(){
                    this.position = [];
                }
            }

            // 绘制分数
            function drawScore(){
                ctx.fillStyle = "#FFF";
                ctx.strokeStyle = "#000";
                ctx.lineWidth = 2;
                ctx.font = "35px Teko";
                if(state.current == state.game){
                    ctx.fillText(score, cvs.width/2 - 10, 50);
                    ctx.strokeText(score, cvs.width/2 - 10, 50);
                }
            }

            function showGameOver(){
                overlay.style.display = "block";
                scoreVal.innerHTML = score;
            }

            window.resetGame = function(){
                bird.speed = 0;
                bird.y = 150;
                pipes.reset();
                score = 0;
                frames = 0;
                state.current = state.getReady;
                overlay.style.display = "none";
            }

            // 游戏循环
            function loop(){
                bg.draw();
                pipes.draw();
                pipes.update();
                bird.draw();
                bird.update();
                drawScore();
                
                if(state.current == state.getReady){
                    ctx.fillStyle = "#FFF";
                    ctx.font = "20px Arial";
                    ctx.fillText("Click to Jump!", 100, 200);
                }
                
                frames++;
                requestAnimationFrame(loop);
            }
            loop();
        </script>
    </body>
    </html>
    """

    # --- 3. 界面布局 ---
    
    col_game, col_rank = st.columns([2, 1])

    # 👉 左侧：游戏区
    with col_game:
        with st.container(border=True):
            # 嵌入 HTML5 游戏
            components.html(game_html, height=500)
            
            st.divider()
            st.markdown("### 📝 登记战绩")
            st.caption("游戏结束后，请手动输入屏幕上显示的 Score 来保存记录")
            
            # 手动提交分数表单
            with st.form("score_submit"):
                c1, c2 = st.columns([3, 1])
                with c1:
                    input_score = st.number_input("本局得分", min_value=0, step=1, label_visibility="collapsed")
                with c2:
                    submitted = st.form_submit_button("💾 保存", use_container_width=True)
                
                if submitted:
                    if input_score > 0:
                        is_new_record, final_score = update_score(user_info['name'], input_score)
                        if is_new_record:
                            st.balloons()
                            st.success(f"🎉 牛！打破了个人纪录！最高分更新为: {final_score}")
                            st.rerun()
                        else:
                            st.info(f"保存成功。不过你的历史最高分还是: {final_score}，继续加油！")
                    else:
                        st.warning("0分就别存啦~")

    # 👉 右侧：排行榜
    with col_rank:
        st.subheader("🏆 飞行大师榜")
        st.caption("比比谁飞得更远 (最高分制)")
        
        leaderboard_data = get_leaderboard()
        
        if leaderboard_data:
            # 按分数从高到低排序
            sorted_rank = sorted(leaderboard_data.items(), key=lambda item: item[1], reverse=True)
            
            for idx, (name, score) in enumerate(sorted_rank):
                rank_num = idx + 1
                
                medal = "🕊️"
                if rank_num == 1: medal = "🥇"
                elif rank_num == 2: medal = "🥈"
                elif rank_num == 3: medal = "🥉"
                
                bg_color = "#f0f2f6"
                if name == user_info['name']:
                    bg_color = "#E0F7FA" # 蓝色高亮
                    name = f"{name} (我)"

                st.markdown(f"""
                <div style="
                    background-color: {bg_color};
                    padding: 10px;
                    border-radius: 8px;
                    margin-bottom: 8px;
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                ">
                    <span style="font-weight:bold;">{medal} {rank_num}. {name}</span>
                    <span style="color:#2E8B57; font-weight:bold;">{score} m</span>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("虚位以待，快来创造第一个记录！")
