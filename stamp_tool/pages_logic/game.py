import streamlit as st
import streamlit.components.v1 as components

# ==========================================
# 🐦 极简版像素鸟 HTML (无任何依赖，纯原生)
# ==========================================
FLAPPY_GAME_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
    /* 强制背景色，防止透明 */
    body { margin: 0; padding: 0; background-color: #f0f0f0; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; font-family: sans-serif; }
    canvas { 
        background-color: #70c5ce; 
        border: 4px solid #333; 
        border-radius: 4px; 
        box-shadow: 0 4px 10px rgba(0,0,0,0.3);
        display: block;
    }
    p { color: #333; font-weight: bold; margin-bottom: 10px; }
</style>
</head>
<body>
    <p>👇 点击下方蓝色区域起飞</p>
    <canvas id="gameCanvas" width="300" height="400"></canvas>

<script>
    var cvs = document.getElementById("gameCanvas");
    var ctx = cvs.getContext("2d");

    // 游戏变量
    var frames = 0;
    var bg = { draw: function(){ ctx.fillStyle="#70c5ce"; ctx.fillRect(0,0,cvs.width,cvs.height); ctx.fillStyle="#ded895"; ctx.fillRect(0,cvs.height-50,cvs.width,50); } };
    var bird = {
        x: 50, y: 150, r: 10, v: 0, g: 0.25, jump: 4.6,
        draw: function(){ ctx.fillStyle="yellow"; ctx.beginPath(); ctx.arc(this.x,this.y,this.r,0,Math.PI*2); ctx.fill(); ctx.stroke(); },
        flap: function(){ this.v = -this.jump; },
        update: function(){ this.v += this.g; this.y += this.v; if(this.y+this.r >= cvs.height-50){ this.y=cvs.height-50-this.r; state.curr = state.over; } }
    };
    var pipes = {
        pos: [], w: 40, h: 120, gap: 100, dx: 2,
        draw: function(){
            for(var i=0; i<this.pos.length; i++){
                var p = this.pos[i];
                ctx.fillStyle="green"; 
                ctx.fillRect(p.x, 0, this.w, this.h+p.y);
                ctx.fillRect(p.x, p.y+this.h+this.gap, this.w, cvs.height);
            }
        },
        update: function(){
            if(frames%100==0) this.pos.push({x:cvs.width, y:Math.floor(Math.random()*150)-100});
            for(var i=0; i<this.pos.length; i++){
                var p = this.pos[i];
                p.x -= this.dx;
                // 碰撞检测
                if(bird.x+bird.r > p.x && bird.x-bird.r < p.x+this.w){
                    if(bird.y-bird.r < p.y+this.h || bird.y+bird.r > p.y+this.h+this.gap) state.curr = state.over;
                }
                if(p.x+this.w <= 0) this.pos.shift();
            }
        },
        reset: function(){ this.pos = []; }
    };
    var state = { curr: 0, getReady: 0, game: 1, over: 2 };

    function clickHandler(){
        switch(state.curr){
            case state.getReady: state.curr = state.game; break;
            case state.game: bird.flap(); break;
            case state.over: bird.y=150; bird.v=0; pipes.reset(); state.curr=state.getReady; frames=0; break;
        }
    }
    cvs.addEventListener("click", clickHandler);
    window.addEventListener("keydown", function(e){ if(e.code=="Space"){ e.preventDefault(); clickHandler(); }});

    function loop(){
        bg.draw();
        if(state.curr == state.game){ pipes.draw(); pipes.update(); }
        bird.draw(); 
        if(state.curr == state.game) bird.update();
        
        ctx.fillStyle="white"; ctx.font="20px Arial"; ctx.textAlign="center";
        if(state.curr == state.getReady) ctx.fillText("点击起飞", cvs.width/2, 200);
        if(state.curr == state.over) ctx.fillText("GAME OVER", cvs.width/2, 200);
        
        frames++;
        requestAnimationFrame(loop);
    }
    loop();
</script>
</body>
</html>
"""

# ==========================================
# 2. Python 页面主逻辑
# ==========================================
def page_game(user_info):
    st.header("🎮 最终测试版")
    st.warning("⚠️ 调试模式：请检查下方是否有内容显示")
    
    # --- 🔴 测试 1: 红盒子检测 ---
    st.write("### 1. 基础环境检测")
    st.caption("如果你看不到下面这个【红色的方块】，说明你的浏览器拦截了嵌入组件，请更换 Chrome 浏览器或关闭广告拦截插件。")
    
    components.html(
        """<div style="width:100%; height:50px; background-color:red; color:white; display:flex; align-items:center; justify-content:center;">🔴 基础组件测试通过</div>""", 
        height=60
    )
    
    st.divider()

    # --- 🐦 测试 2: 游戏加载 ---
    st.write("### 2. 像素鸟游戏")
    st.caption("这里不再分栏，直接铺满显示，防止画面被挤压。")
    
    # 直接渲染，不放在 col 里面
    components.html(FLAPPY_GAME_HTML, height=450, scrolling=False)
    
    st.info("💡 如果看到了红色方块但看不到游戏画面，请按 F12 截图发给开发者排查。")
