<script setup>
// Eyes that follow the pointer, inside a field of dots that scatters and springs back.
// Idea: the eye tracker and particles blocks on bencho.dev. Written for Overture.
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { animate, fit, reducedMotion } from "../motion.js";
import { theme, pick } from "../theme.js";
import { play } from "../sound.js";

const field = ref(null);
const cube = ref(null);
const eyes = ref(null);
const shut = ref(false);

const REACH = 84;
const RINGS = 7;
const pointer = { x: -1e4, y: -1e4 };
const look = { x: 0, y: 0, vx: 0, vy: 0 };
let dots = [];
let ctx = null;
let width = 0;
let height = 0;
let shape = 0;
let wave = null;
let timer = 0;
const cleanup = [];

// Each shape is the distance to its outline in a given direction.
const TAU = Math.PI * 2;
const polygon = (sides, turn = 0) => (a) => {
  const step = TAU / sides;
  const b = ((((a + turn) % step) + step) % step) - step / 2;
  return (Math.cos(step / 2) / Math.cos(b)) * 1.12;
};
const SHAPES = [() => 1, polygon(4), polygon(6, Math.PI / 6), (a) => 1 + 0.17 * Math.cos(a * 6), polygon(3, Math.PI / 6)];

function aim() {
  const outline = SHAPES[shape];
  const max = Math.min(width, height) / 2 - 10;
  for (const dot of dots) {
    const r = Math.min(outline(dot.angle), 1.3) * max * (0.6 + 0.26 * dot.ring);
    dot.hx = width / 2 + Math.cos(dot.angle) * r;
    dot.hy = height / 2 + Math.sin(dot.angle) * r;
  }
}

function draw() {
  ctx.clearRect(0, 0, width, height);
  for (const dot of dots) {
    const away = Math.min(1, Math.hypot(dot.x - dot.hx, dot.y - dot.hy) / 40);
    ctx.globalAlpha = dot.light * (0.75 + away * 0.25);
    ctx.fillStyle = dot.red || away > 0.35 ? pick("#c4161f", "#e5383f") : pick("#512f2d", "#f4ecea");
    ctx.beginPath();
    ctx.arc(dot.x, dot.y, dot.size + away * 0.5, 0, TAU);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
}

function step() {
  if (!width) return;
  const box = field.value.getBoundingClientRect();
  const px = pointer.x - box.left;
  const py = pointer.y - box.top;
  if (wave) {
    wave.r += 11;
    if (wave.r > Math.max(width, height)) wave = null;
  }
  for (const dot of dots) {
    let dx = dot.x - px;
    let dy = dot.y - py;
    const near = Math.hypot(dx, dy) || 1;
    if (near < REACH) {
      const push = (1 - near / REACH) * 2.4;
      dot.vx += (dx / near) * push;
      dot.vy += (dy / near) * push;
    }
    if (wave) {
      dx = dot.x - width / 2;
      dy = dot.y - height / 2;
      const far = Math.hypot(dx, dy) || 1;
      if (Math.abs(far - wave.r) < 16) {
        dot.vx += (dx / far) * 2.3;
        dot.vy += (dy / far) * 2.3;
      }
    }
    dot.vx = (dot.vx + (dot.hx - dot.x) * 0.022) * 0.87;
    dot.vy = (dot.vy + (dot.hy - dot.y) * 0.022) * 0.87;
    dot.x += dot.vx;
    dot.y += dot.vy;
  }
  draw();

  // Before the first pointer move, look straight ahead.
  let tx = 0;
  let ty = 0;
  if (pointer.x > -1e3) {
    const dx = px - width / 2;
    const dy = py - height / 2;
    const reach = 1 / (Math.hypot(dx, dy) + 160);
    tx = dx * reach;
    ty = dy * reach;
  }
  look.vx = (look.vx + (tx - look.x) * 0.09) * 0.76;
  look.vy = (look.vy + (ty - look.y) * 0.09) * 0.76;
  look.x += look.vx;
  look.y += look.vy;
  eyes.value.style.transform = `translate(${look.x * 30}px, ${look.y * 28}px)`;
  cube.value.style.transform = `perspective(500px) rotateX(${-look.y * 22}deg) rotateY(${look.x * 22}deg)`;
}

function blink(times = 1) {
  shut.value = true;
  setTimeout(() => {
    shut.value = false;
    if (times > 1) setTimeout(() => blink(times - 1), 130);
  }, 110);
}

function blinkLater() {
  timer = setTimeout(() => {
    if (!document.hidden) blink(Math.random() < 0.25 ? 2 : 1);
    blinkLater();
  }, 2200 + Math.random() * 3800);
}

function press() {
  play("wave");
  shape = (shape + 1) % SHAPES.length;
  aim();
  if (reducedMotion()) {
    for (const dot of dots) Object.assign(dot, { x: dot.hx, y: dot.hy });
    draw();
    return;
  }
  wave = { r: 30 };
  blink(2);
}

onMounted(() => {
  dots = Array.from({ length: 560 }, (_, i) => ({
    angle: (i / 560) * TAU * RINGS + (i % RINGS) * 0.02,
    ring: Math.floor((i / 560) * RINGS) / (RINGS - 1),
    x: 0, y: 0, vx: 0, vy: 0, hx: 0, hy: 0,
    size: 0.8 + Math.random() * 0.8,
    light: 0.25 + Math.random() * 0.55,
    red: Math.random() < 0.3,
  }));
  const fitted = fit(field.value, (w, h) => {
    const first = !width;
    width = w;
    height = h;
    aim();
    for (const dot of dots) {
      if (first && !reducedMotion()) Object.assign(dot, { x: w / 2, y: h / 2 });
      else Object.assign(dot, { x: dot.hx, y: dot.hy });
    }
    draw();
  });
  ctx = fitted.ctx;
  const move = (e) => { pointer.x = e.clientX; pointer.y = e.clientY; };
  const lift = (e) => { if (e.pointerType === "touch") pointer.x = pointer.y = -1e4; };
  addEventListener("pointermove", move, { passive: true });
  addEventListener("pointerup", lift);
  addEventListener("pointercancel", lift);
  cleanup.push(fitted.stop, () => {
    removeEventListener("pointermove", move);
    removeEventListener("pointerup", lift);
    removeEventListener("pointercancel", lift);
  });
  if (!reducedMotion()) {
    cleanup.push(animate(step, 60));
    blinkLater();
  }
});
watch(theme, () => { if (width) draw(); }); // under reduced motion nothing else would repaint
onBeforeUnmount(() => { clearTimeout(timer); cleanup.forEach((stop) => stop()); });
</script>

<template>
  <div class="watcher">
    <canvas ref="field" aria-hidden="true" />
    <button ref="cube" type="button" class="cube" aria-label="Send a wave through the dots" @click="press" @pointerenter="play('hover')">
      <span ref="eyes" class="eyes" :class="{ shut }"><i /><i /></span>
    </button>
  </div>
</template>

<style scoped>
.watcher { position: relative; width: 100%; height: 100%; display: grid; place-items: center; }
canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
.cube {
  position: relative; width: var(--cube, 104px); aspect-ratio: 1; border-radius: 29%; display: grid; place-items: center;
  background: linear-gradient(150deg, light-dark(#f6eae8, #3a1114), light-dark(#d6bfbc, #16090a) 70%); touch-action: manipulation;
  box-shadow: inset 0 1px light-dark(rgba(246, 234, 232, .95), rgba(255, 220, 215, .18)), 0 18px 50px light-dark(rgba(87, 40, 38, .2), rgba(0, 0, 0, .6)), 0 0 70px light-dark(rgba(196, 22, 31, .136), rgba(229, 56, 63, .16));
}
.cube:active { scale: .94; }
.cube:focus-visible { border-radius: 29%; }
.eyes { display: flex; gap: 13px; }
.eyes i { width: 11px; height: 20px; border-radius: 6px; background: var(--ink); transition: scale .09s ease-in-out; }
.shut i { scale: 1.15 .08; }
</style>
