<script setup>
// Eyes that follow the pointer, inside a field of dots that scatters and springs back.
// It wears photochromic glasses: clear in the dark theme, and they darken slowly in the light one.
// Idea: the eye tracker and particles blocks on bencho.dev. Written for Overture.
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { animate, fit, reducedMotion } from "../motion.js";
import { theme, pick } from "../theme.js";
import { play } from "../sound.js";

const field = ref(null);
const cube = ref(null);
const eyes = ref(null);
const glasses = ref(null);
const shut = ref(false);

// One lens around 0 0, a little flatter on top, and its frame parts. The other side is its mirror image.
const LENS = "M-13.5-4.5C-13.5-10.8-9-12.5 0-12.5S13.5-10.8 13.5-4.5C13.5 5.5 8 13.5 0 13.5S-13.5 5.5-13.5-4.5Z";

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
  // The glasses turn with the head, and the eyes move a little further behind them.
  const unit = cube.value.clientWidth / 104;
  eyes.value.style.transform = `translate(${look.x * 23 * unit}px, ${look.y * 26 * unit}px)`;
  glasses.value.style.transform = `translate(${look.x * 17 * unit}px, ${look.y * 23 * unit}px)`;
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
      <span class="face">
        <span ref="eyes" class="eyes" :class="{ shut }"><i /><i /></span>
        <svg ref="glasses" viewBox="-46 -46 92 92" aria-hidden="true">
          <defs>
            <linearGradient id="lens-tint" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#4a1013" stop-opacity=".74" /><stop offset="1" stop-color="#7d2a2c" stop-opacity=".3" /></linearGradient>
            <linearGradient id="lens-metal" gradientUnits="userSpaceOnUse" x1="-30" y1="-14" x2="30" y2="14"><stop class="m1" /><stop class="m2" offset=".5" /><stop class="m1" offset="1" /></linearGradient>
            <clipPath id="lens-edge"><path :d="LENS" /></clipPath>
          </defs>
          <g v-for="side in [-1, 1]" :key="side" :transform="`translate(${side * 17.5} 0)`">
            <path class="clear" :d="LENS" /><path class="tint" :d="LENS" />
            <path class="glare" d="M-13 6 1-15h5L-9 12zM-6 13 9-11h2L-3 14z" clip-path="url(#lens-edge)" />
          </g>
          <g v-for="layer in ['cast', 'frame']" :key="layer" :class="layer">
            <path v-for="side in [-1, 1]" :key="side" :transform="`translate(${side * 17.5} 0) scale(${side} 1)`" :d="`${LENS}M13.3-6.5 17-7.5 60-10`" />
            <path d="M-4.3-4.5Q0-8.5 4.3-4.5" />
          </g>
        </svg>
      </span>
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
.face { --u: calc(var(--cube, 104px) / 104); position: absolute; inset: 0; display: grid; place-items: center; overflow: hidden; border-radius: inherit; }
.face > * { grid-area: 1 / 1; }
.face svg { width: 100%; height: 100%; overflow: visible; fill: none; stroke-linecap: round; stroke-linejoin: round; }
.clear { fill: light-dark(rgba(255, 250, 248, .1), rgba(255, 170, 178, .09)); }
/* Like real ones, they take their time to darken and to clear. */
.tint { fill: url(#lens-tint); opacity: 0; transition: opacity 1.8s ease-out; } [data-theme=light] .tint { opacity: 1; transition: opacity 2.6s ease-in-out .3s; }
.glare { fill: #fff; opacity: .13; }
.frame { stroke: url(#lens-metal); stroke-width: 1.45; } .m1 { stop-color: light-dark(#3b0d10, #d98a92); } .m2 { stop-color: light-dark(#7a2a2d, #ffc4c9); }
.cast { stroke: #000; stroke-width: 1.45; opacity: .2; transform: translate(.8px, 2.2px); }
.eyes { display: flex; gap: calc(28 * var(--u)); }
.eyes i { width: calc(11 * var(--u)); height: calc(19 * var(--u)); border-radius: calc(6 * var(--u)); background: var(--ink); transition: scale .09s ease-in-out; }
.shut i { scale: 1.15 .08; }
</style>
