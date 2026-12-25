<script setup>
// Adapted from Inspira UI's Interactive Hover Button (see INSPIRA-UI-LICENSE).
import { play } from "../sound.js";

defineProps({ text: { type: String, required: true } });
</script>

<template>
  <button type="button" @pointerenter="play('hover')">
    <i aria-hidden="true" />
    <span class="rest">{{ text }}</span>
    <span class="lit" aria-hidden="true">{{ text }}
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14m-7-7 7 7-7 7" /></svg>
    </span>
  </button>
</template>

<style scoped>
button { position: relative; overflow: hidden; border: 1px solid var(--line); border-radius: 99px; padding: 11px 26px 11px 42px; font-weight: 500; background: light-dark(#f6eae8, #0b0607); }
i { position: absolute; left: 20px; top: calc(50% - 4px); width: 8px; height: 8px; border-radius: 50%; background: var(--red); transition: scale .45s ease, background .45s; }
span { display: inline-block; white-space: nowrap; transition: translate .3s, opacity .3s; position: relative; }
.lit { color: var(--pale); position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; gap: 8px; translate: 48px; opacity: 0; }
button:hover i, button:focus-visible i { scale: 90; background: var(--blood); }
button:hover .rest, button:focus-visible .rest { translate: 48px; opacity: 0; }
button:hover .lit, button:focus-visible .lit { translate: 0; opacity: 1; }
</style>
