<script setup>
// After Inspira UI's Morphing Tabs (MIT, see INSPIRA-UI-LICENSE): neighbouring tabs melt together
// and the open one pulls away. The liquid shapes sit in their own layer, so the words stay sharp.
import { play } from "../sound.js";

defineProps({ tabs: { type: Array, required: true } }); // { to, label, more }
</script>

<template>
  <nav aria-label="Pages">
    <div class="row blobs" aria-hidden="true">
      <span v-for="t in tabs" :key="t.to" :class="{ on: $route.path.startsWith(t.to) }">{{ t.label }}<span v-if="t.more" class="more">{{ t.more }}</span></span>
    </div>
    <div class="row">
      <RouterLink v-for="t in tabs" :key="t.to" :to="t.to" :class="{ on: $route.path.startsWith(t.to) }" @click="play('go')">{{ t.label }}<span v-if="t.more" class="more">{{ t.more }}</span></RouterLink>
    </div>
    <svg width="0" height="0" aria-hidden="true"><filter id="goo" x="-20%" y="-60%" width="140%" height="220%" color-interpolation-filters="sRGB">
      <feGaussianBlur in="SourceGraphic" stdDeviation="5" result="blur" />
      <feColorMatrix in="blur" type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 30 -11" />
    </filter></svg>
  </nav>
</template>

<style scoped>
nav { position: relative; font-size: 14.5px; }
.row { position: relative; display: flex; }
.row > * { padding: 6px 15px; color: var(--soft); white-space: pre; transition: margin .5s cubic-bezier(.3, .8, .3, 1), color .2s, background .4s; }
.row > .on { margin: 0 14px; color: var(--pale); }
.row > .on:first-child { margin-left: 0; } .row > .on:last-child { margin-right: 0; }
a:not(.on):hover { color: var(--ink); } a:focus-visible { outline-offset: -2px; border-radius: 12px; }
/* Safari repaints only this box, so it has to cover the filter's blur, and its own layer lets it move cleanly. */
.row.blobs { position: absolute; inset: -24px; padding: 24px; pointer-events: none; filter: url(#goo); will-change: transform; }
.blobs > * { color: transparent; background: light-dark(#d4bdba, #231314); } .blobs > .on { color: transparent; background: var(--blood); }
svg { position: absolute; }
@media (max-width: 640px) { nav { font-size: 13.5px; } .row > * { padding: 6px 9px; } .row > .on { margin: 0 8px; } .more { display: none; } }
</style>
