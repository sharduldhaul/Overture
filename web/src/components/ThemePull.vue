<script setup>
// The dark mode switch: a glass bead pulled along a curved groove around the plus button.
// Idea: "Dark mode toggle" by Camden (Designownow). Written for Overture.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { reducedMotion } from "../motion.js";
import { play } from "../sound.js";
import { theme } from "../theme.js";

// The groove shares its centre with the plus button. 0 is its top end (light), 1 its right end (dark).
const CX = 46;
const CY = 104;
const R = 62;
const point = (t) => { const a = (1 - t) * Math.PI / 2; return [CX + R * Math.cos(a), CY - R * Math.sin(a)]; };
const [[ax, ay], [bx, by]] = [point(-0.07), point(1.07)];
const GROOVE = `M${ax} ${ay}A${R} ${R} 0 0 1 ${bx} ${by}`;
const GLOW = [[21, 0.07], [18, 0.09], [15, 0.11], [12, 0.13], [9, 0.16], [6, 0.2], [3, 0.24]]; // widths and strengths: a soft edge without a blur filter

const box = ref(null);
const goal = () => (theme.value === "dark" ? 1 : 0);
let at = goal();
let target = at;
let speed = 0;
let frame = 0;
let held = false;
let moved = false;
let from = [0, 0];

function place() {
  const [x, y] = point(at);
  const pull = Math.min(1, Math.abs(speed) * 16);
  const style = box.value.style;
  style.setProperty("--x", `${x}px`);
  style.setProperty("--y", `${y}px`);
  style.setProperty("--turn", `${(at - 1) * 90}deg`);
  style.setProperty("--long", `${48 + pull * 16}px`); // the bead stretches while it is pulled
  style.setProperty("--slip", `${8 - 16 * at - Math.sign(speed) * pull * 4}px`); // and its button slides inside
  style.setProperty("--t", Math.max(0, Math.min(1, at)));
}
function settle(value) {
  if (theme.value === value) return;
  theme.value = value;
  play(value === "dark" ? "on" : "off");
}
function step() {
  frame = 0;
  speed = held ? (speed + (target - at) * 0.16) * 0.62 : (speed + (target - at) * 0.045) * 0.8;
  at += speed;
  if (!held && Math.abs(target - at) < 0.15) settle(target ? "dark" : "light");
  if (!held && Math.abs(target - at) < 0.0005 && Math.abs(speed) < 0.0005) { at = target; speed = 0; }
  place();
  if (held || at !== target) frame = requestAnimationFrame(step);
}
function go(value) {
  target = value;
  if (reducedMotion()) { at = value; speed = 0; settle(value ? "dark" : "light"); place(); return; }
  frame ||= requestAnimationFrame(step);
}

function down(event) {
  if (event.button) return;
  held = true;
  moved = false;
  from = [event.clientX, event.clientY];
  event.currentTarget.setPointerCapture(event.pointerId);
}
function drag(event) {
  if (!held) return;
  if (!moved && Math.hypot(event.clientX - from[0], event.clientY - from[1]) < 5) return;
  moved = true;
  const area = box.value.getBoundingClientRect();
  const size = area.width / 150;
  const angle = Math.atan2(CY - (event.clientY - area.top) / size, (event.clientX - area.left) / size - CX);
  target = Math.max(-0.04, Math.min(1.04, 1 - angle / (Math.PI / 2)));
  if (angle < -Math.PI / 2) target = -0.04; // past the far side, stay at the nearer end
  if (reducedMotion()) { at = target; place(); } else frame ||= requestAnimationFrame(step);
}
function up() {
  if (!held) return;
  held = false;
  if (moved) go(target > 0.5 ? 1 : 0);
}
function press() {
  if (moved) { moved = false; return; } // the click that ends a pull
  go(target > 0.5 ? 0 : 1);
}
onMounted(place);
onBeforeUnmount(() => cancelAnimationFrame(frame));
</script>

<template>
  <div ref="box" class="pull">
    <svg viewBox="0 0 150 150" aria-hidden="true">
      <defs>
        <linearGradient id="pull-rim" gradientUnits="userSpaceOnUse" x1="10" y1="30" x2="120" y2="130"><stop class="r1" /><stop class="r2" offset=".6" /><stop class="r3" offset="1" /></linearGradient>
        <linearGradient id="pull-glow" gradientUnits="userSpaceOnUse" :x1="ax" :y1="ay" :x2="bx" :y2="by"><stop class="g1" /><stop class="g2" offset=".85" /></linearGradient>
        <mask id="pull-cut" maskUnits="userSpaceOnUse" x="-10" y="-10" width="170" height="170"><rect x="-10" y="-10" width="170" height="170" fill="#fff" /><path :d="GROOVE" fill="none" stroke="#000" stroke-width="23" stroke-linecap="round" /></mask>
      </defs>
      <path class="bed" :d="GROOVE" stroke-width="24" />
      <path class="rim" :d="GROOVE" stroke-width="25.5" mask="url(#pull-cut)" />
      <g class="glow"><path v-for="[width, strength] in GLOW" :key="width" :d="GROOVE" pathLength="1" :stroke-width="width" :stroke-opacity="strength" /></g>
      <path class="hit" :d="GROOVE" stroke-width="26" @click="go(target > 0.5 ? 0 : 1)" />
    </svg>
    <button type="button" role="switch" :aria-checked="theme === 'dark'" aria-label="Dark mode" @pointerenter="play('hover')"
      @pointerdown="down" @pointermove="drag" @pointerup="up" @pointercancel="up" @click="press">
      <span class="bead">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
          <path v-for="n in 8" :key="n" d="M12 3.5v3.6" :transform="`rotate(${n * 45} 12 12)`" /></svg>
      </span>
    </button>
  </div>
</template>

<style scoped>
.pull { position: fixed; left: 0; bottom: 0; z-index: 14; width: 150px; height: 150px; transform-origin: 0 100%; pointer-events: none; view-transition-name: theme-pull; }
.pull > svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
.pull > svg path { fill: none; stroke-linecap: round; }
/* Solid, so words that scroll underneath do not show through. */
.bed { stroke: light-dark(#dc9f99, #080304); }
.rim { stroke: url(#pull-rim); }
.r1 { stop-color: light-dark(rgba(87, 40, 38, .3), rgba(255, 228, 224, .4)); } .r2 { stop-color: light-dark(rgba(87, 40, 38, .1), rgba(255, 228, 224, .1)); } .r3 { stop-color: light-dark(#f6eae8, rgba(255, 228, 224, .16)); }
.glow { opacity: var(--t); }
.glow path { stroke: url(#pull-glow); stroke-dasharray: calc(var(--t) * .93 + .03) 2; }
.g1 { stop-color: #b0121b; stop-opacity: .25; } .g2 { stop-color: #ff2f38; }
.pull > svg .hit { stroke: transparent; pointer-events: stroke; cursor: var(--hand); }
button {
  position: absolute; left: 0; top: 0; width: 34px; height: var(--long); display: grid; place-items: center; border-radius: 17px; pointer-events: auto; touch-action: none;
  transform: translate(var(--x), var(--y)) translate(-50%, -50%) rotate(var(--turn));
  background:
    radial-gradient(circle at 50% calc(50% - var(--slip) * 1.5), rgba(255, 47, 56, calc(var(--t) * .85)), transparent 13px),
    linear-gradient(165deg, light-dark(#f6eae8, #8d7371), light-dark(#e7d0cc, #4a2f30) 48%, light-dark(#d0b9b6, #2b1617));
  box-shadow: inset 0 0 0 1px light-dark(rgba(246, 234, 232, .95), rgba(255, 232, 229, .42)), inset 0 -3px 7px light-dark(rgba(87, 40, 38, .12), rgba(255, 220, 216, .16)), 0 0 0 .5px light-dark(rgba(87, 40, 38, .25), transparent), 5px 10px 22px light-dark(rgba(87, 40, 38, .3), rgba(0, 0, 0, .75));
}
/* The thin streak of light where the glow meets the bead. */
button::before { content: ""; position: absolute; left: 50%; top: 0; width: 74px; height: 1px; translate: -50%; rotate: -14deg; opacity: calc(var(--t) * .55); background: linear-gradient(90deg, transparent, #ffd9d5 45%, transparent); pointer-events: none; }
button:focus-visible { border-radius: 17px; }
.bead {
  width: 25px; height: 25px; display: grid; place-items: center; border-radius: 50%; color: light-dark(#a30f19, #fff3f1); transform: translateY(var(--slip));
  background: linear-gradient(150deg, light-dark(#d9c2bf, #2c1718), light-dark(#f6eae8, #a58d8a)); box-shadow: 0 1px 4px light-dark(rgba(87, 40, 38, .28), rgba(0, 0, 0, .5));
}
.bead svg { width: 15px; height: 15px; transition: rotate .5s var(--spring); } button:hover .bead svg { rotate: 45deg; }
@media (max-width: 640px) { .pull { scale: .86; } }
</style>
