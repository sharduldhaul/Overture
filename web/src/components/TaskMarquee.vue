<script setup>
// One quiet word under the home page. Pointing at it lets the open tasks drift past.
// After Inspira UI's Marquee (MIT, see INSPIRA-UI-LICENSE).
import { computed, ref } from "vue";
import { play } from "../sound.js";
import { projects, store } from "../store.js";

const shown = ref(false);
const tasks = computed(() => store.data.tasks.slice(0, 30).map((t, i) => {
  const home = projects.value.some((p) => p.name === t.project);
  return { ...t, key: i, to: home ? { name: "project", params: { name: t.project }, query: { tab: "tasks" } } : "/time" };
}));
// The same calm speed whatever the length.
const seconds = computed(() => Math.max(24, tasks.value.reduce((n, t) => n + t.text.length + (t.project?.length ?? 0) + 6, 0) * 0.2));

let timer = 0;
function set(value) {
  clearTimeout(timer);
  timer = setTimeout(() => {
    if (value && !shown.value) play("open");
    shown.value = value;
  }, value ? 90 : 260);
}
</script>

<template>
  <section v-if="tasks.length" class="queue" :class="{ shown }" aria-label="Open tasks" @pointerenter="set(true)" @pointerleave="set(false)" @focusin="set(true)" @focusout="set(false)">
    <RouterLink to="/time" class="hint" @click="play('go')"><i aria-hidden="true" />In the queue</RouterLink>
    <div v-if="shown" class="window">
      <div class="belt" :style="{ animationDuration: `${seconds}s` }">
        <!-- The second copy fills the gap as the first one leaves. -->
        <ul v-for="copy in 2" :key="copy" :aria-hidden="copy === 2 || undefined">
          <li v-for="t in tasks" :key="t.key"><RouterLink :to="t.to" :tabindex="copy === 2 ? -1 : undefined" @click="play('go')"><span v-if="t.project" class="soft">{{ t.project }}</span>{{ t.text }}</RouterLink></li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
.queue { position: fixed; z-index: 14; left: 294px; right: 294px; bottom: 26px; height: 44px; display: grid; align-items: center; font-size: 14px; }
.queue > * { grid-area: 1 / 1; }
.hint { justify-self: center; display: flex; align-items: center; gap: 9px; padding: 8px 14px; color: var(--soft); transition: opacity .25s, translate .35s; }
.hint i { width: 5px; height: 5px; border-radius: 50%; background: var(--red); }
.shown .hint { opacity: 0; translate: 0 6px; pointer-events: none; }
.window { overflow: hidden; animation: appear .4s ease-out; mask-image: linear-gradient(90deg, transparent, #000 14%, #000 86%, transparent); -webkit-mask-image: linear-gradient(90deg, transparent, #000 14%, #000 86%, transparent); }
.belt { display: flex; width: max-content; min-width: 200%; animation: drift linear infinite; }
/* It is only on screen while the pointer is over it, so pointing cannot pause it. Tabbing through does. */
.belt:has(:focus-visible) { animation-play-state: paused; }
.belt ul { display: flex; flex: 1 0 auto; justify-content: space-around; }
.belt a { display: block; padding: 8px 20px; white-space: nowrap; transition: color .2s; } .belt a:hover { color: light-dark(#b5121b, #ff8d90); }
.belt .soft { margin-right: 9px; }
@keyframes drift { to { transform: translateX(-50%); } }
@keyframes appear { from { opacity: 0; transform: translateY(6px); } }
@media (max-width: 1000px), (max-height: 640px) { .queue { display: none; } }
@media (prefers-reduced-motion: reduce) { .window { overflow-x: auto; } .belt { animation: none; } .belt ul + ul { display: none; } }
</style>
