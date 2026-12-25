<script setup>
// A dotted drawing for a project. The name decides its details, so it looks the same on every visit.
// `shape` picks the family; without it the name does.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { pick } from "../theme.js";
import { animate, fit, reducedMotion, seeded } from "../motion.js";

const props = defineProps({ name: { type: String, required: true }, shape: { type: Number, default: -1 }, count: { type: Number, default: 1500 } });
const canvas = ref(null);
const { sin, cos, PI, abs, sqrt } = Math;

// Each family turns two random numbers into a point in a unit square, plus a brightness.
const FAMILIES = {
  leaf(u, v) {
    const spine = [0.12 + 0.76 * u, 0.92 - 0.62 * u - 0.14 * sin(PI * u)];
    const w = (v - 0.5) * 0.5 * sin(PI * u) ** 0.8;
    return [spine[0] + w * 0.72, spine[1] + w * 0.8, 0.35 + abs(v - 0.5) * 1.3];
  },
  arc(u, v) {
    const a = PI * (1.08 + 0.84 * u);
    const r = 0.44 + (v - 0.5) * 0.2 * sin(PI * u);
    return [0.5 + r * cos(a), 0.94 + r * 1.15 * sin(a), 0.3 + 0.7 * v];
  },
  wave(u, v) {
    const y = 0.64 + 0.12 * sin(u * 7 + v * 1.8) + (v - 0.5) * 0.26;
    return [u, y, 0.25 + 0.75 * (0.5 + 0.5 * cos(u * 7 + v * 1.8))];
  },
  helix(u, v) {
    const side = v < 0.5 ? 0 : PI;
    const a = u * 9 + side;
    const spread = ((v * 2) % 1 - 0.5) * 0.05;
    return [0.5 + 0.27 * sin(a) + (u - 0.5) * 0.3 + spread, 0.3 + 0.66 * u, 0.35 + 0.65 * (0.5 + 0.5 * cos(a))];
  },
  orbit(u, v) {
    if (v < 0.42) {
      const r = 0.17 * sqrt(v / 0.42);
      return [0.5 + r * cos(u * 2 * PI), 0.64 + r * sin(u * 2 * PI), 0.35 + r * 3];
    }
    const a = u * 2 * PI;
    const r = 0.36 + 0.12 * ((v - 0.42) / 0.58);
    const x = r * cos(a);
    const y = r * 0.3 * sin(a);
    return [0.5 + x * 0.93 - y * 0.35, 0.64 + x * -0.35 + y * 0.93, 0.4 + 0.5 * v];
  },
  jet(u, v) {
    const s = (v - 0.5) * 2;
    const lane = Math.round(s * 5) / 5;
    const reach = u ** 0.7;
    return [0.12 + 0.86 * reach, 0.86 - 0.42 * reach + lane * 0.36 * reach ** 1.5 + (s - lane) * 0.12 * reach, 1 - 0.7 * reach];
  },
};

let stops = [];
onMounted(() => {
  const random = seeded(props.name);
  const names = Object.keys(FAMILIES);
  const own = Math.floor(random() * names.length);
  const shape = FAMILIES[names[props.shape < 0 ? own : props.shape % names.length]];
  const mirror = random() < 0.5;
  const points = Array.from({ length: props.count }, () => {
    const [x, y, light] = shape(random(), random());
    return {
      x: mirror ? 1 - x : x, y, fromX: random(), fromY: random() * 0.4 + 0.6, wait: random() * 0.5,
      light: Math.min(1, light * (0.5 + 0.7 * random())), red: random() < 0.3,
      phase: random() * 2 * PI, size: random() < 0.15 ? 2.6 : 1.8,
    };
  });
  let w = 0;
  let h = 0;
  let began = 0;
  let stop = null;
  const draw = (t) => {
    if (!w) return;
    began ||= t;
    const age = reducedMotion() ? 9 : t - began;
    ctx.clearRect(0, 0, w, h);
    for (const p of points) {
      const k = Math.min(1, Math.max(0, (age - p.wait) / 1.1));
      const e = 1 - (1 - k) ** 3;
      const x = p.fromX + (p.x - p.fromX) * e + 0.007 * sin(t * 0.32 + p.phase + p.y * 5);
      const y = p.fromY + (p.y - p.fromY) * e + 0.007 * cos(t * 0.27 + p.phase + p.x * 5);
      ctx.globalAlpha = p.light * e * (0.78 + 0.22 * sin(t * 0.7 + p.phase));
      ctx.fillStyle = p.red ? pick("#c4161f", "#e5383f") : pick("#714c4a", "#f4e4df");
      ctx.fillRect(Math.round(x * w / 3.5) * 3.5, Math.round(y * h / 3.5) * 3.5, p.size, p.size);
    }
  };
  const fitted = fit(canvas.value, (width, height) => { w = width; h = height; draw(performance.now() / 1000); });
  const ctx = fitted.ctx;
  const watcher = new IntersectionObserver(([entry]) => {
    stop?.();
    stop = entry.isIntersecting ? animate(draw, 20) : null;
  });
  watcher.observe(canvas.value);
  stops = [fitted.stop, () => watcher.disconnect(), () => stop?.()];
});
onBeforeUnmount(() => stops.forEach((s) => s()));
</script>

<template><canvas ref="canvas" aria-hidden="true" /></template>

<style scoped>
canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
</style>
