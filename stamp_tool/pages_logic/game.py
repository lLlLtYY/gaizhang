import streamlit as st
import streamlit.components.v1 as components
import random
import time

# ==========================================
# 🎮 1. 像素鸟 (Flappy Bird) - HTML
# ==========================================
GAME_FLAPPY = """
<!DOCTYPE html>
<html>
<head>
<style>
  body { margin:0; background:#222; display:flex; justify-content:center; align-items:center; height:100vh; overflow:hidden; font-family:sans-serif; }
  canvas { background:#70c5ce; border:4px solid #fff; border-radius:4px; box-shadow:0 0 20px #000; cursor:pointer; }
</style>
</head>
<body>
<canvas id="c" width="320" height="480"></canvas>
<script>
var c=document.getElementById("c"), x=c.getContext("2d");
var f=0, s={curr:0, get:0, play:1, over:2};
var bird={x:50,y:150,v:0,g:0.25,j:4.6,draw:function(){x.fillStyle="#ff0";x.beginPath();x.arc(this.x,this.y,12,0,7);x.fill();x.stroke();},up:function(){this.v+=this.g;this.y+=this.v;if(this.y>=430){this.y=430;s.curr=s.over;}}};
var pipes={p:[],w:50,h:150,dx:2,draw:function(){for(var i of this.p){x.fillStyle="#0f0";x.fillRect(i.x,0,this.w,i.y);x.fillRect(i.x,i.y+120,this.w,480);}},up:function(){if(f%100==0)this.p.push({x:320,y:Math.random()*200+50});for(var i of this.p){i.x-=this.dx;if(bird.x+12>i.x&&bird.x-12<i.x+this.w&&(bird.y-12<i.y||bird.y+12>i.y+120))s.curr=s.over;if(i.x<-50)this.p.shift();}}};
function loop(){
  x.fillStyle="#70c5ce";x.fillRect(0,0,320,480);
  x.fillStyle="#8B4513";x.fillRect(0,430,320,50);
  if(s.curr==s.play){pipes.draw();pipes.up();} bird.draw(); if(s.curr==s.play)bird.up();
  x.fillStyle="#fff";x.font="30px Arial";x.textAlign="center";
  if(s.curr==s.get)x.fillText("点击起飞",160,200);
  if(s.curr==s.over)x.fillText("GAME OVER",160,200);
  f++; requestAnimationFrame(loop);
}
c.onclick=function(){switch(s.curr){case s.get:s.curr=s.play;break;case s.play:bird.v=-bird.j;break;case s.over:bird.y=150;pipes.p=[];s.curr=s.get;break;}};
loop();
</script>
</body>
</html>
"""

# ==========================================
# 🐍 2. 贪吃蛇 (Snake) - HTML
# ==========================================
GAME_SNAKE = """
<!DOCTYPE html>
<html>
<head><style>body{background:#000;display:flex;justify-content:center;height:100vh;margin:0;align-items:center;color:#fff;font-family:sans-serif;}canvas{border:2px solid #555;box-shadow:0 0 20px rgba(0,255,0,0.2);}</style></head>
<body>
<canvas id="gc" width="400" height="400"></canvas>
<script>
window.onload=function(){canv=document.getElementById("gc");ctx=canv.getContext("2d");document.addEventListener("keydown",keyPush);setInterval(game,1000/15);}
px=py=10; gs=tc=20; ax=ay=15; xv=yv=0; trail=[]; tail=5;
function game(){
    px+=xv; py+=yv;
    if(px<0)px=tc-1; if(px>tc-1)px=0; if(py<0)py=tc-1; if(py>tc-1)py=0;
    ctx.fillStyle="black"; ctx.fillRect(0,0,canv.width,canv.height);
    ctx.fillStyle="lime";
    for(var i=0;i<trail.length;i++){ ctx.fillRect(trail[i].x*gs,trail[i].y*gs,gs-2,gs-2); if(trail[i].x==px && trail[i].y==py) tail=5; }
    trail.push({x:px,y:py}); while(trail.length>tail) trail.shift();
    if(ax==px && ay==py){ tail++; ax=Math.floor(Math.random()*tc); ay=Math.floor(Math.random()*tc); }
    ctx.fillStyle="red"; ctx.fillRect(ax*gs,ay*gs,gs-2,gs-2);
}
function keyPush(evt){
    switch(evt.keyCode){ case 37:xv=-1;yv=0;break; case 38:xv=0;yv=-1;break; case 39:xv=1;yv=0;break; case 40:xv=0;yv=1;break; }
}
</script>
</body>
</html>
"""

# ==========================================
# 🧱 3. 打砖块 (Breakout) - HTML
# ==========================================
GAME_BREAKOUT = """
<!DOCTYPE html>
<html>
<head><style>body{background:#222;display:flex;justify-content:center;height:100vh;margin:0;align-items:center;}canvas{background:#eee;border-radius:4px;box-shadow:0 0 20px #000;}</style></head>
<body>
<canvas id="myCanvas" width="480" height="320"></canvas>
<script>
var canvas=document.getElementById("myCanvas"), ctx=canvas.getContext("2d");
var x=canvas.width/2, y=canvas.height-30, dx=2, dy=-2, ballRadius=10;
var paddleHeight=10, paddleWidth=75, paddleX=(canvas.width-paddleWidth)/2;
var rightPressed=false, leftPressed=false;
var brickRowCount=3, brickColumnCount=5, brickWidth=75, brickHeight=20, brickPadding=10, brickOffsetTop=30, brickOffsetLeft=30;
var bricks=[]; for(var c=0;c<brickColumnCount;c++){bricks[c]=[];for(var r=0;r<brickRowCount;r++){bricks[c][r]={x:0,y:0,status:1};}}
document.addEventListener("keydown",function(e){if(e.code=="ArrowRight")rightPressed=true;else if(e.code=="ArrowLeft")leftPressed=true;},false);
document.addEventListener("keyup",function(e){if(e.code=="ArrowRight")rightPressed=false;else if(e.code=="ArrowLeft")leftPressed=false;},false);
document.addEventListener("mousemove",function(e){var rX=e.clientX-canvas.offsetLeft;if(rX>0&&rX<canvas.width){paddleX=rX-paddleWidth/2;}},false);
function draw(){
    ctx.clearRect(0,0,canvas.width,canvas.height);
    for(var c=0;c<brickColumnCount;c++){for(var r=0;r<brickRowCount;r++){if(bricks[c][r].status==1){var bX=(c*(brickWidth+brickPadding))+brickOffsetLeft;var bY=(r*(brickHeight+brickPadding))+brickOffsetTop;bricks[c][r].x=bX;bricks[c][r].y=bY;ctx.beginPath();ctx.rect(bX,bY,brickWidth,brickHeight);ctx.fillStyle="#0095DD";ctx.fill();ctx.closePath();}}}
    ctx.beginPath();ctx.arc(x,y,ballRadius,0,Math.PI*2);ctx.fillStyle="#0095DD";ctx.fill();ctx.closePath();
    ctx.beginPath();ctx.rect(paddleX,canvas.height-paddleHeight,paddleWidth,paddleHeight);ctx.fillStyle="#0095DD";ctx.fill();ctx.closePath();
    if(x+dx>canvas.width-ballRadius||x+dx<ballRadius)dx=-dx;
    if(y+dy<ballRadius)dy=-dy; else if(y+dy>canvas.height-ballRadius){if(x>paddleX&&x<paddleX+paddleWidth)dy=-dy; else {x=canvas.width/2;y=canvas.height-30;dx=2;dy=-2;paddleX=(canvas.width-paddleWidth)/2;}}
    if(rightPressed&&paddleX<canvas.width-paddleWidth)paddleX+=7; else if(leftPressed&&paddleX>0)paddleX-=7;
    x+=dx; y+=dy; requestAnimationFrame(draw);
}
draw();
</script>
</body>
</html>
"""

# ==========================================
# 🎰 4. 幸运老虎机 (纯 Python 逻辑)
# ==========================================
def render_slot_machine():
    st.markdown("### 🎰 试试手气")
    c1, c2, c3 = st.columns(3)
    with c1: s1 = st.empty()
    with c2: s2 = st.empty()
    with c3: s3 = st.empty()
    
    # 初始显示
    for s in [s1, s2, s3]: s.markdown("<h1 style='text-align:center'>❓</h1>", unsafe_allow_html=True)
    
    ITEMS = ["🍎", "🍋", "🍒", "💎", "👑"]
    
    if st.button("🚀 启动 (Start)", type="primary", use_container_width=True):
        # 简单动画
        for _ in range(5):
            s1.markdown(f"<h1 style='text-align:center'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
            s2.markdown(f"<h1 style='text-align:center'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
            s3.markdown(f"<h1 style='text-align:center'>{random.choice(ITEMS)}</h1>", unsafe_allow_html=True)
            time.sleep(0.1)
        
        # 结果
        r1, r2, r3 = random.choice(ITEMS), random.choice(ITEMS), random.choice(ITEMS)
        s1.markdown(f"<h1 style='text-align:center'>{r1}</h1>", unsafe_allow_html=True)
        s2.markdown(f"<h1 style='text-align:center'>{r2}</h1>", unsafe_allow_html=True)
        s3.markdown(f"<h1 style='text-align:center'>{r3}</h1>", unsafe_allow_html=True)
        
        if r1 == r2 == r3:
            st.balloons()
            st.success(f"🎉 天选之子！三个 {r1}！")
        elif r1 == r2 or r2 == r3 or r1 == r3:
            st.info("✨ 运气不错，两个一样！")
        else:
            st.caption("💨 差一点点，再来一次！")

# ==========================================
# 🚀 游戏厅主入口
# ==========================================
def page_game(user_info):
    st.header("🎮 摸鱼游戏厅")
    st.caption(f"玩家: {user_info['name']} | 无需下载，点开即玩")
    
    # 使用 Tabs 标签页来切换游戏
    tab1, tab2, tab3, tab4 = st.tabs(["🐦 像素鸟", "🐍 贪吃蛇", "🧱 打砖块", "🎰 老虎机"])
    
    with tab1:
        st.caption("空格键 / 鼠标点击起飞")
        components.html(GAME_FLAPPY, height=500, scrolling=False)
        
    with tab2:
        st.caption("方向键控制移动")
        components.html(GAME_SNAKE, height=420, scrolling=False)
        
    with tab3:
        st.caption("鼠标或左右键移动挡板")
        components.html(GAME_BREAKOUT, height=340, scrolling=False)
        
    with tab4:
        render_slot_machine()
