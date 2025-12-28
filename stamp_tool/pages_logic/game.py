import streamlit as st
import streamlit.components.v1 as components

# ==========================================
# 1. 游戏代码仓库 (纯 HTML/JS 实现)
# ==========================================

# 🐦 像素鸟 HTML
FLAPPY_BIRD_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
    body { margin: 0; padding: 0; background: #333; display: flex; justify-content: center; align-items: center; height: 100vh; font-family: Arial; }
    canvas { border: 4px solid #fff; border-radius: 8px; box-shadow: 0 0 20px rgba(0,0,0,0.5); background: #70c5ce; }
</style>
</head>
<body>
<canvas id="canvas" width="320" height="480"></canvas>
<script>
    const cvs = document.getElementById("canvas");
    const ctx = cvs.getContext("2d");
    
    let frames = 0;
    const DEGREE = Math.PI/180;
    
    const bg = { draw : function(){ ctx.fillStyle = "#70c5ce"; ctx.fillRect(0,0,cvs.width,cvs.height); ctx.fillStyle="#ded895"; ctx.fillRect(0,cvs.height-50,cvs.width,50); } }
    
    const bird = {
        x : 50, y : 150, radius : 12, speed : 0, gravity : 0.25, jump : 4.6,
        draw : function(){ ctx.fillStyle = "#FFD700"; ctx.beginPath(); ctx.arc(this.x, this.y, this.radius, 0, Math.PI*2); ctx.fill(); ctx.strokeStyle="#fff"; ctx.stroke(); },
        flap : function(){ this.speed = -this.jump; },
        update : function(){
            this.speed += this.gravity; this.y += this.speed;
            if(this.y + this.radius >= cvs.height - 50){ this.y = cvs.height - 50 - this.radius; state.current = state.over; }
        }
    }
    
    const pipes = {
        position : [], w : 50, h : 150, gap : 100, dx : 2,
        draw : function(){
            for(let i=0; i<this.position.length; i++){
                let p = this.position[i];
                let bottomY = p.y + this.h + this.gap;
                ctx.fillStyle = "#2E8B57";
                ctx.fillRect(p.x, 0, this.w, this.h+p.y);
                ctx.fillRect(p.x, bottomY, this.w, cvs.height-bottomY-50);
            }
        },
        update : function(){
            if(frames%100 == 0) this.position.push({x:cvs.width, y:Math.floor(Math.random()*200)-100});
            for(let i=0; i<this.position.length; i++){
                let p = this.position[i];
                p.x -= this.dx;
                if(bird.x+bird.radius > p.x && bird.x-bird.radius < p.x+this.w){
                    if(bird.y-bird.radius < p.y+this.h || bird.y+bird.radius > p.y+this.h+this.gap){ state.current = state.over; }
                }
                if(p.x+this.w <= 0) this.position.shift();
            }
        },
        reset : function(){ this.position = []; }
    }
    
    const state = { current: 0, getReady: 0, game: 1, over: 2 };
    
    function clickHandler(){
        switch(state.current){
            case state.getReady: state.current = state.game; break;
            case state.game: bird.flap(); break;
            case state.over: bird.y = 150; bird.speed = 0; pipes.reset(); state.current = state.getReady; break;
        }
    }
    
    cvs.addEventListener("click", clickHandler);
    window.addEventListener("keydown", function(e){ if(e.code=="Space") clickHandler(); });
    
    function loop(){
        bg.draw();
        if(state.current == state.game){ pipes.draw(); pipes.update(); }
        bird.draw();
        if(state.current == state.game) bird.update();
        
        ctx.fillStyle = "#FFF"; ctx.font = "30px Arial"; ctx.textAlign="center";
        if(state.current == state.getReady) ctx.fillText("点击起飞", cvs.width/2, 200);
        if(state.current == state.over) ctx.fillText("游戏结束 (点我重开)", cvs.width/2, 200);
        
        frames++;
        requestAnimationFrame(loop);
    }
    loop();
</script>
</body>
</html>
"""

# 🐍 贪吃蛇 HTML
SNAKE_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
    body { background: #222; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; color: white; font-family: sans-serif; }
    canvas { border: 2px solid #555; background: #000; box-shadow: 0 0 20px rgba(0,255,0,0.2); }
    h3 { position: absolute; top: 10px; color: #888; }
</style>
</head>
<body>
<h3>方向键控制 | 吃到自己死</h3>
<canvas id="game" width="400" height="400"></canvas>
<script>
    const canvas = document.getElementById('game');
    const ctx = canvas.getContext('2d');
    
    let speed = 7;
    let tileCount = 20;
    let tileSize = canvas.width / tileCount - 2;
    let headX = 10; let headY = 10;
    let appleX = 5; let appleY = 5;
    let xVelocity = 0; let yVelocity = 0;
    
    const snakeParts = [];
    let tailLength = 2;
    
    function drawGame() {
        changeSnakePosition();
        let result = isGameOver();
        if(result) return;
        
        clearScreen();
        checkAppleCollision();
        drawApple();
        drawSnake();
        setTimeout(drawGame, 1000/ speed);
    }
    
    function isGameOver() {
        let gameOver = false;
        if(xVelocity===0 && yVelocity===0) return false;
        
        if(headX < 0 || headX === tileCount || headY < 0 || headY === tileCount) gameOver = true;
        for(let i=0; i<snakeParts.length; i++){
            let part = snakeParts[i];
            if(part.x === headX && part.y === headY) gameOver = true;
        }
        
        if (gameOver) {
            ctx.fillStyle = "white"; ctx.font = "50px Verdana";
            ctx.fillText("Game Over!", canvas.width / 6.5, canvas.height / 2);
            ctx.font = "20px Verdana";
            ctx.fillText("刷新网页重来", canvas.width / 3.5, canvas.height / 2 + 40);
        }
        return gameOver;
    }
    
    function clearScreen() {
        ctx.fillStyle = 'black'; ctx.fillRect(0,0,canvas.width,canvas.height);
    }
    
    function drawSnake() {
        ctx.fillStyle = 'green';
        for(let i=0; i<snakeParts.length; i++){
            let part = snakeParts[i];
            ctx.fillRect(part.x * tileCount, part.y * tileCount, tileSize, tileSize);
        }
        snakeParts.push(new SnakePart(headX, headY));
        while (snakeParts.length > tailLength) { snakeParts.shift(); }
        ctx.fillStyle = 'orange';
        ctx.fillRect(headX * tileCount, headY * tileCount, tileSize, tileSize);
    }
    
    function drawApple() {
        ctx.fillStyle = "red";
        ctx.fillRect(appleX* tileCount, appleY* tileCount, tileSize, tileSize);
    }
    
    function checkAppleCollision() {
        if(appleX === headX && appleY === headY) {
            appleX = Math.floor(Math.random() * tileCount);
            appleY = Math.floor(Math.random() * tileCount);
            tailLength++;
            speed += 0.2;
        }
    }
    
    function changeSnakePosition() { headX += xVelocity; headY += yVelocity; }
    
    document.body.addEventListener('keydown', keyDown);
    function keyDown(event) {
        // Up
        if(event.keyCode == 38) { if(yVelocity == 1) return; yVelocity = -1; xVelocity = 0; }
        // Down
        if(event.keyCode == 40) { if(yVelocity == -1) return; yVelocity = 1; xVelocity = 0; }
        // Left
        if(event.keyCode == 37) { if(xVelocity == 1) return; yVelocity = 0; xVelocity = -1; }
        // Right
        if(event.keyCode == 39) { if(xVelocity == -1) return; yVelocity = 0; xVelocity = 1; }
    }
    
    class SnakePart{ constructor(x, y){ this.x = x; this.y = y; } }
    
    drawGame();
</script>
</body>
</html>
"""

# 🧱 打砖块 HTML
BREAKOUT_HTML = """
<!DOCTYPE html>
<html>
<head>
<style>
    body { background: #1a1a1a; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
    canvas { background: #eee; border-radius: 4px; box-shadow: 0 0 20px #000; }
</style>
</head>
<body>
<canvas id="myCanvas" width="480" height="320"></canvas>
<script>
    var canvas = document.getElementById("myCanvas");
    var ctx = canvas.getContext("2d");
    var ballRadius = 10;
    var x = canvas.width/2; var y = canvas.height-30;
    var dx = 2; var dy = -2;
    var paddleHeight = 10; var paddleWidth = 75;
    var paddleX = (canvas.width-paddleWidth)/2;
    var rightPressed = false; var leftPressed = false;
    
    var brickRowCount = 3; var brickColumnCount = 5;
    var brickWidth = 75; var brickHeight = 20;
    var brickPadding = 10; var brickOffsetTop = 30; var brickOffsetLeft = 30;
    
    var bricks = [];
    for(var c=0; c<brickColumnCount; c++) {
        bricks[c] = [];
        for(var r=0; r<brickRowCount; r++) { bricks[c][r] = { x: 0, y: 0, status: 1 }; }
    }
    
    document.addEventListener("keydown", keyDownHandler, false);
    document.addEventListener("keyup", keyUpHandler, false);
    document.addEventListener("mousemove", mouseMoveHandler, false);
    
    function keyDownHandler(e) {
        if(e.code  == "ArrowRight") rightPressed = true;
        else if(e.code == 'ArrowLeft') leftPressed = true;
    }
    function keyUpHandler(e) {
        if(e.code == 'ArrowRight') rightPressed = false;
        else if(e.code == 'ArrowLeft') leftPressed = false;
    }
    function mouseMoveHandler(e) {
        var relativeX = e.clientX - canvas.offsetLeft;
        if(relativeX > 0 && relativeX < canvas.width) {
            paddleX = relativeX - paddleWidth/2;
        }
    }
    
    function drawBall() {
        ctx.beginPath(); ctx.arc(x, y, ballRadius, 0, Math.PI*2);
        ctx.fillStyle = "#0095DD"; ctx.fill(); ctx.closePath();
    }
    function drawPaddle() {
        ctx.beginPath(); ctx.rect(paddleX, canvas.height-paddleHeight, paddleWidth, paddleHeight);
        ctx.fillStyle = "#0095DD"; ctx.fill(); ctx.closePath();
    }
    function drawBricks() {
        for(var c=0; c<brickColumnCount; c++) {
            for(var r=0; r<brickRowCount; r++) {
                if(bricks[c][r].status == 1) {
                    var brickX = (c*(brickWidth+brickPadding))+brickOffsetLeft;
                    var brickY = (r*(brickHeight+brickPadding))+brickOffsetTop;
                    bricks[c][r].x = brickX; bricks[c][r].y = brickY;
                    ctx.beginPath();
                    ctx.rect(brickX, brickY, brickWidth, brickHeight);
                    ctx.fillStyle = "#FF6B6B"; ctx.fill(); ctx.closePath();
                }
            }
        }
    }
    
    function collisionDetection() {
        for(var c=0; c<brickColumnCount; c++) {
            for(var r=0; r<brickRowCount; r++) {
                var b = bricks[c][r];
                if(b.status == 1) {
                    if(x > b.x && x < b.x+brickWidth && y > b.y && y < b.y+brickHeight) {
                        dy = -dy; b.status = 0;
                    }
                }
            }
        }
    }
    
    function draw() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        drawBricks(); drawBall(); drawPaddle(); collisionDetection();
        
        if(x + dx > canvas.width-ballRadius || x + dx < ballRadius) { dx = -dx; }
        if(y + dy < ballRadius) { dy = -dy; }
        else if(y + dy > canvas.height-ballRadius) {
            if(x > paddleX && x < paddleX + paddleWidth) { dy = -dy; }
            else {
                // Game Over logic (reset)
                x = canvas.width/2; y = canvas.height-30; dx = 2; dy = -2; paddleX = (canvas.width-paddleWidth)/2;
            }
        }
        
        if(rightPressed && paddleX < canvas.width-paddleWidth) { paddleX += 7; }
        else if(leftPressed && paddleX > 0) { paddleX -= 7; }
        
        x += dx; y += dy;
        requestAnimationFrame(draw);
    }
    draw();
</script>
</body>
</html>
"""

# ==========================================
# 2. Python 页面主逻辑
# ==========================================

def page_game(user_info):
    st.header("🎮 摸鱼游戏厅")
    st.caption(f"欢迎玩家：{user_info['name']} | 放松一下，不记录分数")
    
    # 游戏选择器
    game_choice = st.selectbox(
        "选择你想玩的游戏：",
        ["🐦 像素鸟 (Flappy Bird)", "🐍 贪吃蛇 (Snake)", "🧱 打砖块 (Breakout)"]
    )
    
    st.divider()
    
    # 根据选择显示对应的游戏
    if game_choice == "🐦 像素鸟 (Flappy Bird)":
        st.info("👉 电脑端：空格键或鼠标点击起飞 | 📱 手机端：点击屏幕")
        # 使用 height=520 确保显示完整
        components.html(FLAPPY_BIRD_HTML, height=520)
        
    elif game_choice == "🐍 贪吃蛇 (Snake)":
        st.info("👉 电脑端：使用方向键 (⬆️⬇️⬅️➡️) 控制移动")
        components.html(SNAKE_HTML, height=450)
        
    elif game_choice == "🧱 打砖块 (Breakout)":
        st.info("👉 电脑端：移动鼠标 或 使用左右方向键 (⬅️➡️) 接球")
        components.html(BREAKOUT_HTML, height=360)
