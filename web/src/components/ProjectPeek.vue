<script setup>
// A small, live copy of the project page, shown before you open it. It pans down once to the calendar.
// After Inspira UI's Link Preview (MIT, see INSPIRA-UI-LICENSE), which fetches a screenshot from
// another site; this one draws the page itself, so nothing leaves the computer.
import { easeCubicInOut } from "d3";
import { onBeforeUnmount, onMounted, ref } from "vue";
import { reducedMotion } from "../motion.js";
import Project from "../pages/Project.vue";

defineProps({ name: { type: String, required: true } });
const WIDTH = 820;
const frame = ref(null);
const sheet = ref(null);
const scale = ref(0.36);
let frameId = 0;
onMounted(() => {
  scale.value = frame.value.clientWidth / WIDTH;
  if (reducedMotion()) return;
  // Scrolling, because Chrome does not repaint a moving layer inside a turned 3D card.
  const begin = performance.now() + 1100;
  const step = (now) => {
    const t = Math.min(1, Math.max(0, (now - begin) / 3200));
    const end = (sheet.value.offsetHeight - 170) * scale.value - frame.value.clientHeight; // 170: the page's empty foot
    frame.value.scrollTop = easeCubicInOut(t) * Math.min(end, 440 * scale.value);
    if (t < 1) frameId = requestAnimationFrame(step);
  };
  frameId = requestAnimationFrame(step);
});
onBeforeUnmount(() => cancelAnimationFrame(frameId));
</script>

<template>
  <span ref="frame" class="peek" aria-hidden="true" inert>
    <span class="scale" :style="{ width: `${WIDTH}px`, transform: `scale(${scale})` }">
      <span ref="sheet" class="sheet"><Project :name="name" /></span>
    </span>
  </span>
</template>

<style scoped>
.peek { position: absolute; inset: 0; overflow: hidden; border-radius: 13px; border: 1px solid light-dark(rgba(65, 16, 16, .175), rgba(255, 228, 224, .14)); background: linear-gradient(light-dark(#f6eae8, #0d0506), light-dark(#f6eae8, #020101)); pointer-events: none; animation: pop .5s cubic-bezier(.2, .9, .3, 1.15); transform-origin: center bottom; }
.scale { display: block; transform-origin: 0 0; }
.sheet { display: block; margin-top: -26px; }
@keyframes pop { from { opacity: 0; transform: scale(.6) translateY(18px); } }
</style>
