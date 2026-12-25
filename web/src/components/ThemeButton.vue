<script setup>
// One button for the theme: light, dark, then whatever the computer is set to.
import { play } from "../sound.js";
import { choice } from "../theme.js";

const NEXT = { light: "dark", dark: "system", system: "light" };
function step() {
  choice.value = NEXT[choice.value] ?? "dark";
  play("press");
}
</script>

<template>
  <button type="button" :aria-label="`Theme: ${choice}. Change to ${NEXT[choice]}.`" :title="`Theme: ${choice}`" @click="step">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <Transition name="turn" mode="out-in">
        <g v-if="choice === 'light'" key="light"><circle cx="12" cy="12" r="3.8" /><path d="M12 3.2v2M12 18.8v2M3.2 12h2M18.8 12h2M5.8 5.8l1.4 1.4M16.8 16.8l1.4 1.4M5.8 18.2l1.4-1.4M16.8 7.2l1.4-1.4" /></g>
        <path v-else-if="choice === 'dark'" key="dark" d="M19.5 14.3A8 8 0 0 1 9.7 4.5a8 8 0 1 0 9.8 9.8z" />
        <path v-else key="system" d="M5.5 5h13A1.5 1.5 0 0 1 20 6.5v8a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 14.5v-8A1.5 1.5 0 0 1 5.5 5zM9 19.5h6M12 16v3.5" />
      </Transition>
    </svg>
  </button>
</template>

<style scoped>
button { color: var(--soft); padding: 8px; line-height: 0; } button:hover { color: var(--ink); }
g, path { transform-origin: 12px 12px; }
.turn-enter-active, .turn-leave-active { transition: transform .22s ease-out, opacity .16s; }
.turn-enter-from { opacity: 0; transform: rotate(-60deg) scale(.6); } .turn-leave-to { opacity: 0; transform: rotate(60deg) scale(.6); }
</style>
