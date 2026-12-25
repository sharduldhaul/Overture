<script setup>
// Adapted from Inspira UI's Ripple Button (see INSPIRA-UI-LICENSE).
import { ref } from "vue";
import { play } from "../sound.js";

defineProps({ active: { type: Boolean, default: undefined } });
const ripples = ref([]);

function press(event) {
  const box = event.currentTarget.getBoundingClientRect();
  const size = Math.max(box.width, box.height);
  const keyboard = !event.detail;
  ripples.value.push({
    key: performance.now(), size: `${size}px`,
    left: `${(keyboard ? box.width / 2 : event.clientX - box.left) - size / 2}px`,
    top: `${(keyboard ? box.height / 2 : event.clientY - box.top) - size / 2}px`,
  });
  play("press");
}
</script>

<template>
  <button type="button" :class="{ active }" :aria-pressed="active" @click="press">
    <span class="label"><slot /></span>
    <i v-for="r in ripples" :key="r.key" :style="{ width: r.size, height: r.size, left: r.left, top: r.top }"
      @animationend="ripples = ripples.filter((x) => x.key !== r.key)" />
  </button>
</template>

<style scoped>
button { position: relative; overflow: hidden; padding: 8px 16px; border-radius: 12px; color: var(--soft); transition: color .2s, background .2s; }
button:hover { color: var(--ink); }
.active { color: var(--ink); background: light-dark(rgba(181, 18, 27, .16), rgba(138, 10, 18, .5)); }
.label { position: relative; z-index: 1; }
i { position: absolute; border-radius: 50%; background: var(--red); pointer-events: none; animation: spread .6s ease-out forwards; }
@media (max-width: 640px) { button { padding: 8px 11px; } }
@keyframes spread { from { transform: scale(0); opacity: .6; } to { transform: scale(2); opacity: 0; } }
</style>
