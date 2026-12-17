import os
import streamlit as st
import streamlit.components.v1 as components

# Configura pygame-ce em modo headless para compatibilidade em servidores Linux/Cloud (GitHub / Streamlit Cloud)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

try:
    import pygame  # fornecido pelo pacote pygame-ce

    pygame.init()
    PYGAME_OK = True
    PYGAME_VERSION = pygame.version.ver
except Exception:
    PYGAME_OK = False
    PYGAME_VERSION = "indisponível"

st.set_page_config(
    page_title="Jogo da Cobrinha",
    page_icon="🐍",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Estilo limpo e responsivo (ótimo para mobile e desktop)
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 1rem;
            max-width: 720px;
        }
        h1 {
            text-align: center;
            margin-bottom: 0.25rem;
        }
        .subtitle {
            text-align: center;
            color: #6b7280;
            font-size: 0.95rem;
            margin-bottom: 1rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("<h1>🐍 Jogo da Cobrinha</h1>", unsafe_allow_html=True)
st.markdown(
    "<p class='subtitle'>Mova o mouse (PC) ou toque e arraste (mobile) para guiar a cobrinha. "
    "Coma frutas variadas para crescer e acelerar. Não colida com o próprio corpo!</p>",
    unsafe_allow_html=True,
)

# HTML5 Canvas + JS embutido no Streamlit para 60fps reais com suporte a Mouse e Touch
GAME_HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<style>
  * {
    box-sizing: border-box;
    user-select: none;
    -webkit-user-select: none;
    touch-action: none;
  }
  body {
    margin: 0;
    padding: 0;
    background: transparent;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .hud {
    width: 100%;
    max-width: 600px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 16px;
    margin-bottom: 8px;
    background: #111827;
    color: #f9fafb;
    border-radius: 12px;
    font-size: 16px;
    font-weight: 600;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
  }
  .hud span.badge {
    background: #1f2937;
    padding: 4px 10px;
    border-radius: 8px;
    font-size: 14px;
    color: #34d399;
  }
  .canvas-wrapper {
    position: relative;
    width: 100%;
    max-width: 600px;
    aspect-ratio: 1 / 1;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 10px 25px rgba(0,0,0,0.22);
    border: 3px solid #1f2937;
    background: #0f172a;
  }
  canvas {
    width: 100%;
    height: 100%;
    display: block;
    cursor: crosshair;
  }
  .overlay {
    position: absolute;
    inset: 0;
    background: rgba(15, 23, 42, 0.82);
    backdrop-filter: blur(4px);
    display: none;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    color: #ffffff;
    text-align: center;
    padding: 20px;
  }
  .overlay.visible {
    display: flex;
  }
  .overlay h2 {
    font-size: 2rem;
    margin: 0 0 8px 0;
    color: #f87171;
  }
  .overlay p {
    font-size: 1.15rem;
    margin: 0 0 20px 0;
    color: #e5e7eb;
  }
  button#restartBtn {
    background: linear-gradient(135deg, #10b981, #059669);
    color: white;
    border: none;
    padding: 12px 28px;
    font-size: 1.05rem;
    font-weight: 700;
    border-radius: 999px;
    cursor: pointer;
    box-shadow: 0 4px 14px rgba(16, 185, 129, 0.4);
    transition: transform 0.1s ease, filter 0.15s ease;
  }
  button#restartBtn:hover {
    filter: brightness(1.08);
    transform: translateY(-1px);
  }
  button#restartBtn:active {
    transform: translateY(1px);
  }
</style>
</head>
<body>

<div class="hud">
  <div>Placar: <span id="score">0</span></div>
  <div class="badge">Velocidade: <span id="speed">1.0</span>x</div>
</div>

<div class="canvas-wrapper">
  <canvas id="gameCanvas" width="600" height="600"></canvas>
  <div id="gameOverOverlay" class="overlay">
    <h2>Fim de Jogo!</h2>
    <p>Sua pontuação final: <strong id="finalScore">0</strong></p>
    <button id="restartBtn">Reiniciar</button>
  </div>
</div>

<script>
(() => {
  const canvas = document.getElementById("gameCanvas");
  const ctx = canvas.getContext("2d");
  const scoreEl = document.getElementById("score");
  const speedEl = document.getElementById("speed");
  const finalScoreEl = document.getElementById("finalScore");
  const overlay = document.getElementById("gameOverOverlay");
  const restartBtn = document.getElementById("restartBtn");

  const W = canvas.width;
  const H = canvas.height;

  // Frutas variadas (emoji, cor de destaque/brilho, raio de colisão)
  const FRUITS = [
    { emoji: "🍎", glow: "#ef4444" },
    { emoji: "🍓", glow: "#fb7185" },
    { emoji: "🍊", glow: "#f97316" },
    { emoji: "🍌", glow: "#facc15" },
    { emoji: "🍇", glow: "#a855f7" },
    { emoji: "🍉", glow: "#22c55e" },
    { emoji: "🍒", glow: "#f43f5e" },
    { emoji: "🍍", glow: "#eab308" },
  ];

  // Parâmetros do jogo
  const INITIAL_SPEED = 2.0;        // velocidade inicial baixa
  const SPEED_INCREMENT = 0.18;     // aumento a cada fruta
  const MAX_SPEED = 7.5;            // limite seguro para jogabilidade
  const HEAD_RADIUS = 11;
  const FRUIT_RADIUS = 15;
  const SEGMENT_SPACING = 6;        // distância aproximada entre pontos do corpo
  const GROWTH_PER_FRUIT = 10;      // quantos pontos de trilha crescem por fruta

  let snake = [];
  let targetLength = 25;
  let angle = 0;
  let targetPos = { x: W * 0.7, y: H * 0.5 };
  let speed = INITIAL_SPEED;
  let score = 0;
  let fruit = null;
  let gameOver = false;
  let animId = null;

  function randomFruit() {
    const margin = 36;
    const item = FRUITS[Math.floor(Math.random() * FRUITS.length)];
    return {
      x: margin + Math.random() * (W - margin * 2),
      y: margin + Math.random() * (H - margin * 2),
      emoji: item.emoji,
      glow: item.glow,
      pulse: 0,
    };
  }

  function resetGame() {
    score = 0;
    speed = INITIAL_SPEED;
    angle = 0;
    targetLength = 25;
    gameOver = false;

    const startX = W / 2;
    const startY = H / 2;
    targetPos = { x: startX + 120, y: startY };

    snake = [];
    for (let i = 0; i < targetLength; i++) {
      snake.push({ x: startX - i * 3, y: startY });
    }

    fruit = randomFruit();
    updateHUD();
    overlay.classList.remove("visible");

    if (animId) cancelAnimationFrame(animId);
    loop();
  }

  function updateHUD() {
    scoreEl.textContent = score;
    speedEl.textContent = (speed / INITIAL_SPEED).toFixed(1);
  }

  // Conversão precisa de coordenadas (Mouse / Touch) para o Canvas responsivo
  function setTargetFromClient(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const scaleX = W / rect.width;
    const scaleY = H / rect.height;
    targetPos.x = (clientX - rect.left) * scaleX;
    targetPos.y = (clientY - rect.top) * scaleY;
  }

  // Entrada Mouse (Desktop)
  canvas.addEventListener("mousemove", (e) => {
    setTargetFromClient(e.clientX, e.clientY);
  });

  // Entrada Touch (Mobile)
  canvas.addEventListener("touchstart", (e) => {
    e.preventDefault();
    if (e.touches.length > 0) {
      setTargetFromClient(e.touches[0].clientX, e.touches[0].clientY);
    }
  }, { passive: false });

  canvas.addEventListener("touchmove", (e) => {
    e.preventDefault();
    if (e.touches.length > 0) {
      setTargetFromClient(e.touches[0].clientX, e.touches[0].clientY);
    }
  }, { passive: false });

  restartBtn.addEventListener("click", resetGame);

  function update() {
    if (gameOver) return;

    const head = snake[0];
    const dx = targetPos.x - head.x;
    const dy = targetPos.y - head.y;

    // Atualiza direção suavemente em direção ao ponteiro/toque
    if (Math.hypot(dx, dy) > 4) {
      const desiredAngle = Math.atan2(dy, dx);
      let diff = desiredAngle - angle;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      angle += diff * 0.22; // curva fluida
    }

    // Movimento contínuo
    let newX = head.x + Math.cos(angle) * speed;
    let newY = head.y + Math.sin(angle) * speed;

    // Tela aberta sem obstáculos: atravessa as bordas (wrap-around)
    if (newX < 0) newX += W;
    if (newX > W) newX -= W;
    if (newY < 0) newY += H;
    if (newY > H) newY -= H;

    // Adiciona nova cabeça
    snake.unshift({ x: newX, y: newY });

    // Mantém o tamanho desejado
    while (snake.length > targetLength) {
      snake.pop();
    }

    // Colisão com a fruta
    const distFruit = Math.hypot(newX - fruit.x, newY - fruit.y);
    if (distFruit < HEAD_RADIUS + FRUIT_RADIUS) {
      score += 1;
      targetLength += GROWTH_PER_FRUIT;
      speed = Math.min(MAX_SPEED, speed + SPEED_INCREMENT);
      fruit = randomFruit();
      updateHUD();
    }

    // Colisão com o próprio corpo (ignora os segmentos próximos da cabeça e saltos de borda)
    const minSelfCheckIndex = 24;
    for (let i = minSelfCheckIndex; i < snake.length; i++) {
      const seg = snake[i];
      const d = Math.hypot(newX - seg.x, newY - seg.y);
      if (d < HEAD_RADIUS * 1.1) {
        triggerGameOver();
        break;
      }
    }

    fruit.pulse += 0.08;
  }

  function triggerGameOver() {
    gameOver = true;
    finalScoreEl.textContent = score;
    overlay.classList.add("visible");
  }

  function drawGrid() {
    ctx.strokeStyle = "rgba(148, 163, 184, 0.08)";
    ctx.lineWidth = 1;
    const step = 30;
    for (let x = 0; x <= W; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, H);
      ctx.stroke();
    }
    for (let y = 0; y <= H; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
      ctx.stroke();
    }
  }

  function draw() {
    // Fundo
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, W, H);
    drawGrid();

    // Fruta com brilho sutil
    const pulseScale = 1 + Math.sin(fruit.pulse) * 0.08;
    ctx.save();
    ctx.translate(fruit.x, fruit.y);
    ctx.scale(pulseScale, pulseScale);
    ctx.shadowColor = fruit.glow;
    ctx.shadowBlur = 16;
    ctx.font = "28px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(fruit.emoji, 0, 2);
    ctx.restore();

    // Corpo da cobrinha (do rabo até a cabeça)
    for (let i = snake.length - 1; i >= 0; i--) {
      const seg = snake[i];
      const t = i / snake.length;
      const radius = HEAD_RADIUS * (0.58 + 0.42 * (1 - t));

      ctx.beginPath();
      ctx.arc(seg.x, seg.y, radius, 0, Math.PI * 2);
      if (i === 0) {
        ctx.fillStyle = "#34d399";
      } else {
        // Gradiente suave ao longo do corpo
        const lightness = 42 - t * 14;
        ctx.fillStyle = `hsl(158, 72%, ${lightness}%)`;
      }
      ctx.fill();
    }

    // Olhos na cabeça acompanhando o ângulo
    const head = snake[0];
    const eyeOffsetDist = 4.5;
    const eyeSpread = 0.65;
    for (const side of [-1, 1]) {
      const ex = head.x + Math.cos(angle + side * eyeSpread) * eyeOffsetDist;
      const ey = head.y + Math.sin(angle + side * eyeSpread) * eyeOffsetDist;
      ctx.beginPath();
      ctx.arc(ex, ey, 2.3, 0, Math.PI * 2);
      ctx.fillStyle = "#0f172a";
      ctx.fill();
    }
  }

  function loop() {
    update();
    draw();
    if (!gameOver) {
      animId = requestAnimationFrame(loop);
    }
  }

  resetGame();
})();
</script>
</body>
</html>
"""

components.html(GAME_HTML, height=690, scrolling=False)

with st.expander("Informações técnicas"):
    st.write(f"**pygame-ce** carregado em modo headless: `{PYGAME_OK}` (versão `{PYGAME_VERSION}`).")
    st.write(
        "A renderização e captura de mouse/touch rodam diretamente no navegador via Canvas HTML5 "
        "dentro deste único arquivo Streamlit, garantindo fluidez em desktop e mobile após deploy."
    )
