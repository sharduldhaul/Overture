<script setup>
// Adapted from Inspira UI's sparkles (MIT, see INSPIRA-UI-LICENSE).
import { onBeforeUnmount, onMounted, ref } from "vue";
import { pick } from "../theme.js";
import { animate, fit } from "../motion.js";

const canvas = ref(null);
const cleanup = [];

onMounted(() => {
  let size = null;
  const points = Array.from({ length: 340 }, () => ({
    x: Math.random(), y: Math.random(), r: 0.5 + Math.random() * 0.9,
    vx: (Math.random() - 0.5) * 0.008, vy: -0.004 - Math.random() * 0.01,
    phase: Math.random() * 6.3, pace: 0.5 + Math.random() * 1.1, red: Math.random() < 0.55,
  }));
  const { ctx, stop } = fit(canvas.value, (w, h) => { size = { w, h }; draw(20); });
  const wrap = (n) => ((n % 1) + 1) % 1;
  function draw(t) {
    if (!size) return;
    ctx.clearRect(0, 0, size.w, size.h);
    for (const p of points) {
      ctx.globalAlpha = 0.12 + 0.78 * (0.5 + 0.5 * Math.sin(t * p.pace + p.phase)) ** 2;
      ctx.fillStyle = p.red ? pick("#c4161f", "#ff5a5f") : pick("#81514e", "#ffeae6");
      ctx.beginPath();
      ctx.arc(wrap(p.x + p.vx * t) * size.w, wrap(p.y + p.vy * t) * size.h, p.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  cleanup.push(stop, animate(draw, 30));
});
onBeforeUnmount(() => cleanup.forEach((stop) => stop()));
</script>

<template>
  <div class="sparkles"><canvas ref="canvas" aria-hidden="true" /><div class="name"><slot /></div></div>
</template>

<style scoped>
.sparkles { position: relative; min-height: 220px; display: grid; place-items: center; text-align: center; }
canvas {
  position: absolute; inset: 0; width: 100%; height: 100%;
  mask-image: radial-gradient(ellipse 40% 50% at 50% 50%, #000 30%, transparent); -webkit-mask-image: radial-gradient(ellipse 40% 50% at 50% 50%, #000 30%, transparent);
}
.name { position: relative; max-width: 100%; padding: 0 12px 16px; }
.name::after {
  content: ""; position: absolute; left: 50%; bottom: 0; translate: -50%; width: min(420px, 90%); height: 1px;
  background: linear-gradient(90deg, transparent, var(--red), transparent); box-shadow: 0 0 22px 1px light-dark(rgba(196, 22, 31, .468), rgba(229, 56, 63, .55));
}
</style>
