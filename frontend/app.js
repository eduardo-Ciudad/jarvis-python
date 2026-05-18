'use strict';

// ── Constants ─────────────────────────────────────────────────────────────────

const WS_URL = 'ws://127.0.0.1:8765';
const C = { CYAN: '#00d4ff', BRIGHT: '#00ffff', BLUE: '#0099cc', WHITE: '#ffffff', DIM: '#004466' };
const TWO_PI = Math.PI * 2;

const STATE_META = {
  idle:         { label: 'Aguardando...',   cls: 'state-idle' },
  ouvindo:      { label: 'Ouvindo...',      cls: 'state-ouvindo' },
  transcrevendo:{ label: 'Transcrevendo...', cls: 'state-ouvindo' },
  pensando:     { label: 'Pensando...',     cls: 'state-pensando' },
  falando:      { label: 'Falando...',      cls: 'state-falando' },
};

// ── DOM refs ──────────────────────────────────────────────────────────────────

const canvas      = document.getElementById('hologram');
const ctx         = canvas.getContext('2d');
const statusLabel = document.getElementById('status-label');
const statusText  = document.getElementById('status-text');
const userText    = document.getElementById('user-text');
const jarvisText  = document.getElementById('jarvis-text');
const wsIndicator = document.getElementById('ws-indicator');
const wsDot       = document.getElementById('ws-dot');
const wsLabel     = document.getElementById('ws-label');

const W = canvas.width;   // 400
const H = canvas.height;  // 400
const cx = W / 2;
const cy = H / 2;

// ── State ─────────────────────────────────────────────────────────────────────

let currentState = 'idle';
let time = 0;
let lastTimestamp = null;

// Particles
const PARTICLE_COUNT = 45;
const particles = Array.from({ length: PARTICLE_COUNT }, () => ({
  x: Math.random() * W,
  y: Math.random() * H,
  vx: (Math.random() - 0.5) * 0.4,
  vy: (Math.random() - 0.5) * 0.4,
  r: Math.random() * 1.4 + 0.4,
  opacity: Math.random() * 0.4 + 0.1,
}));

// Sonar rings (listening state)
let sonarRings = [];
let lastSonarTime = 0;

// Orbital dots (thinking state)
const ORBITAL_COUNT = 8;
const orbitalDots = Array.from({ length: ORBITAL_COUNT }, (_, i) => ({
  angle: (i / ORBITAL_COUNT) * TWO_PI,
  radius: 100 + (i % 3) * 18,
  speed: 0.28 + (i % 3) * 0.12,
}));

// Speaker bars (speaking state)
const BAR_COUNT = 64;
const speakerBars    = new Float32Array(BAR_COUNT).fill(8);
const speakerTargets = new Float32Array(BAR_COUNT).fill(8);
let lastBarTime = 0;

// ── Helpers ───────────────────────────────────────────────────────────────────

function glow(color, size) {
  ctx.shadowColor = color;
  ctx.shadowBlur = size;
}
function noGlow() {
  ctx.shadowBlur = 0;
}

// ── Draw: shared base circle ─────────────────────────────────────────────────

function drawBase() {
  const pulse = Math.sin(time * 1.8) * 0.12 + 0.88;

  // Core fill gradient
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, 68);
  g.addColorStop(0,   `rgba(0, 212, 255, ${0.18 * pulse})`);
  g.addColorStop(0.55, 'rgba(0, 80, 160, 0.06)');
  g.addColorStop(1,    'rgba(0, 0, 0, 0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, 68, 0, TWO_PI);
  ctx.fill();

  // Outer ring
  glow(C.CYAN, 10 * pulse);
  ctx.strokeStyle = `rgba(0, 212, 255, ${0.55 * pulse})`;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(cx, cy, 62, 0, TWO_PI);
  ctx.stroke();
  noGlow();

  // Inner ring
  ctx.strokeStyle = `rgba(0, 212, 255, ${0.25 * pulse})`;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, 45, 0, TWO_PI);
  ctx.stroke();

  // Center dot
  glow(C.BRIGHT, 14);
  ctx.fillStyle = `rgba(0, 255, 255, ${0.9 * pulse})`;
  ctx.beginPath();
  ctx.arc(cx, cy, 3.5, 0, TWO_PI);
  ctx.fill();
  noGlow();
}

// ── Draw: floating particles ─────────────────────────────────────────────────

function drawParticles() {
  const speedMult = currentState === 'pensando' ? 1.6
                  : currentState === 'falando'  ? 1.3
                  : 1;
  ctx.fillStyle = C.CYAN;
  particles.forEach(p => {
    p.x += p.vx * speedMult;
    p.y += p.vy * speedMult;
    if (p.x < 0) p.x = W;
    if (p.x > W) p.x = 0;
    if (p.y < 0) p.y = H;
    if (p.y > H) p.y = 0;
    ctx.globalAlpha = p.opacity;
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.r, 0, TWO_PI);
    ctx.fill();
  });
  ctx.globalAlpha = 1;
}

// ── Draw: IDLE ────────────────────────────────────────────────────────────────

function drawIdle() {
  const rings = [
    { r: 82,  phase: 0,              speed: 0.9 },
    { r: 112, phase: Math.PI / 2.5,  speed: 0.6 },
    { r: 145, phase: Math.PI,        speed: 0.4 },
  ];
  rings.forEach(({ r, phase, speed }) => {
    const a = Math.sin(time * speed + phase) * 0.28 + 0.35;
    ctx.strokeStyle = `rgba(0, 212, 255, ${a})`;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, TWO_PI);
    ctx.stroke();
  });
}

// ── Draw: OUVINDO (listening) ─────────────────────────────────────────────────

function drawOuvindo() {
  // Spawn sonar ring every ~420ms
  if (time - lastSonarTime > 0.42) {
    sonarRings.push({ r: 0, opacity: 1 });
    lastSonarTime = time;
  }

  sonarRings = sonarRings.filter(ring => ring.opacity > 0.02);
  sonarRings.forEach(ring => {
    ring.r += 1.8;
    ring.opacity = Math.max(0, 1 - ring.r / 175);
    glow(C.BRIGHT, 8 * ring.opacity);
    ctx.strokeStyle = `rgba(0, 255, 255, ${ring.opacity})`;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(cx, cy, ring.r, 0, TWO_PI);
    ctx.stroke();
    noGlow();
  });

  // Bright center glow
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, 85);
  g.addColorStop(0, 'rgba(0, 255, 255, 0.28)');
  g.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, 85, 0, TWO_PI);
  ctx.fill();
}

// ── Draw: PENSANDO (thinking) ─────────────────────────────────────────────────

function drawPensando() {
  // Outer dashed rotating ring
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(time * 0.45);
  ctx.setLineDash([12, 6]);
  glow('#0099ff', 8);
  ctx.strokeStyle = 'rgba(0, 153, 255, 0.65)';
  ctx.lineWidth = 1.8;
  ctx.beginPath();
  ctx.arc(0, 0, 135, 0, TWO_PI);
  ctx.stroke();
  ctx.setLineDash([]);
  noGlow();
  ctx.restore();

  // Inner ring counter-rotating
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(-time * 0.7);
  ctx.setLineDash([5, 12]);
  ctx.strokeStyle = 'rgba(0, 120, 200, 0.45)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(0, 0, 105, 0, TWO_PI);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.restore();

  // Orbiting dots
  orbitalDots.forEach(dot => {
    dot.angle += dot.speed * 0.016;
    const x = cx + Math.cos(dot.angle) * dot.radius;
    const y = cy + Math.sin(dot.angle) * dot.radius;
    const trail = 0.6 + Math.sin(dot.angle * 3) * 0.25;
    glow(C.CYAN, 6);
    ctx.fillStyle = `rgba(0, 212, 255, ${trail})`;
    ctx.beginPath();
    ctx.arc(x, y, 3, 0, TWO_PI);
    ctx.fill();
    noGlow();
  });

  // Subtle center hex grid overlay (rotating hexagons)
  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(time * 0.15);
  ctx.strokeStyle = 'rgba(0, 100, 200, 0.18)';
  ctx.lineWidth = 1;
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * TWO_PI;
    const r = 30;
    const nx = Math.cos(a) * r;
    const ny = Math.sin(a) * r;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(nx, ny);
    ctx.stroke();
  }
  ctx.restore();
}

// ── Draw: FALANDO (speaking) ──────────────────────────────────────────────────

function drawFalando() {
  const INNER_R = 78;
  const MAX_BAR = 52;

  // Randomise targets every ~80ms
  if (time - lastBarTime > 0.08) {
    for (let i = 0; i < BAR_COUNT; i++) {
      if (Math.random() < 0.25) {
        speakerTargets[i] = 8 + Math.pow(Math.random(), 1.4) * MAX_BAR;
      }
    }
    lastBarTime = time;
  }

  // Smooth interpolation toward targets
  for (let i = 0; i < BAR_COUNT; i++) {
    speakerBars[i] += (speakerTargets[i] - speakerBars[i]) * 0.18;
  }

  for (let i = 0; i < BAR_COUNT; i++) {
    const angle = (i / BAR_COUNT) * TWO_PI - Math.PI / 2;
    const barH  = speakerBars[i];
    const x1 = cx + Math.cos(angle) * INNER_R;
    const y1 = cy + Math.sin(angle) * INNER_R;
    const x2 = cx + Math.cos(angle) * (INNER_R + barH);
    const y2 = cy + Math.sin(angle) * (INNER_R + barH);

    const intensity = barH / (8 + MAX_BAR);
    const alpha = 0.35 + intensity * 0.65;
    const r = Math.round(0 + intensity * 80);
    const g2 = Math.round(180 + intensity * 75);
    const b = 255;

    glow(`rgb(${r},${g2},${b})`, 6 * intensity);
    ctx.strokeStyle = `rgba(${r}, ${g2}, ${b}, ${alpha})`;
    ctx.lineWidth = 2.2;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }
  ctx.lineCap = 'butt';
  noGlow();

  // Center pulse
  const pulse = 0.75 + Math.sin(time * 8) * 0.25;
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, 82);
  g.addColorStop(0, `rgba(0, 212, 255, ${0.38 * pulse})`);
  g.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, 82, 0, TWO_PI);
  ctx.fill();
}

// ── Main animation loop ───────────────────────────────────────────────────────

function animate(timestamp) {
  if (!lastTimestamp) lastTimestamp = timestamp;
  const dt = Math.min((timestamp - lastTimestamp) / 1000, 0.05); // cap at 50ms
  lastTimestamp = timestamp;
  time += dt;

  ctx.clearRect(0, 0, W, H);

  drawParticles();
  drawBase();

  switch (currentState) {
    case 'idle':          drawIdle();    break;
    case 'ouvindo':
    case 'transcrevendo': drawOuvindo(); break;
    case 'pensando':      drawPensando();break;
    case 'falando':       drawFalando(); break;
  }

  requestAnimationFrame(animate);
}

requestAnimationFrame(animate);

// ── UI updates ────────────────────────────────────────────────────────────────

function setState(state) {
  if (!STATE_META[state]) return;
  currentState = state;

  const { label, cls } = STATE_META[state];
  statusText.textContent = label;

  // Remove all state classes, add the new one
  statusLabel.className = 'status-label ' + cls;
}

function setUserText(text)   { userText.textContent   = text || '—'; }
function setJarvisText(text) { jarvisText.textContent = text || '—'; }

// ── WebSocket client ──────────────────────────────────────────────────────────

function setWsStatus(connected, error = false) {
  wsDot.className = 'ws-dot' + (connected ? ' connected' : error ? ' error' : '');
  wsLabel.textContent = connected ? 'CONECTADO' : error ? 'ERRO' : 'CONECTANDO...';
}

function connectWS() {
  setWsStatus(false);
  let ws;
  try {
    ws = new WebSocket(WS_URL);
  } catch {
    setWsStatus(false, true);
    setTimeout(connectWS, 4000);
    return;
  }

  ws.onopen = () => {
    setWsStatus(true);
    setState('idle');
  };

  ws.onmessage = ({ data }) => {
    let msg;
    try { msg = JSON.parse(data); } catch { return; }

    switch (msg.event) {
      case 'idle':
      case 'ouvindo':
      case 'transcrevendo':
      case 'pensando':
        setState(msg.event);
        break;
      case 'usuario':
        setUserText(msg.texto);
        break;
      case 'falando':
        setState('falando');
        setJarvisText(msg.texto);
        break;
    }
  };

  ws.onclose = () => {
    setWsStatus(false);
    setState('idle');
    sonarRings = [];
    setTimeout(connectWS, 3000);
  };

  ws.onerror = () => setWsStatus(false, true);
}

connectWS();
