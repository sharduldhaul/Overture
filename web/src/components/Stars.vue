<script setup>
// A faint, slow version of Inspira UI's stars background (MIT, see INSPIRA-UI-LICENSE).
import { onBeforeUnmount, onMounted, ref } from "vue";
import { pick } from "../theme.js";
import { animate, fit } from "../motion.js";

const canvas = ref(null);
const cleanup = [];

onMounted(() => {
  let size = null;
  const stars = Array.from({ length: 130 }, () => {
    const depth = Math.random();
    return { x: Math.random(), y: Math.random(), r: 0.4 + depth * 0.7, speed: 1 + depth * 3, light: 0.1 + depth * 0.25, phase: Math.random() * 6.3 };
  });
  const { ctx, stop } = fit(canvas.value, (w, h) => { size = { w, h }; draw(20); });
  function draw(t) {
    if (!size) return;
    ctx.clearRect(0, 0, size.w, size.h);
    ctx.fillStyle = pick("#81413e", "#ffe9e5");
    for (const s of stars) {
      const y = (((s.y * size.h - s.speed * t) % size.h) + size.h) % size.h;
      ctx.globalAlpha = s.light * (0.75 + 0.25 * Math.sin(t * 0.5 + s.phase));
      ctx.beginPath();
      ctx.arc(s.x * size.w, y, s.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  cleanup.push(stop, animate(draw, 20));
});
onBeforeUnmount(() => cleanup.forEach((stop) => stop()));
</script>

<template><canvas ref="canvas" class="stars" aria-hidden="true" /></template>

<style scoped>
.stars { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; }
</style>
