<script setup>
// Recent agent updates behind a focus switch. Warnings always come through.
import { computed } from "vue";
import { play } from "../sound.js";
import { AGENTS, ago, focus, projects, store } from "../store.js";

const updates = computed(() => projects.value
  .flatMap((p) => p.sessions.map((s) => ({ ...s, project: p.name })))
  .sort((a, b) => b.last - a.last).slice(0, 4));

function toggle() {
  focus.value = !focus.value;
  play(focus.value ? "on" : "off");
}
</script>

<template>
  <aside class="tray" :class="{ quiet: focus }" aria-label="Updates">
    <TransitionGroup name="note" tag="ul">
      <li v-for="w in store.data.warnings.slice(0, 3)" :key="w" class="check"><div><strong>Check this</strong><p>{{ w }}</p></div></li>
      <template v-if="!focus">
        <li v-for="(u, i) in updates" :key="u.project + u.agent + u.last" :style="{ transitionDelay: `${i * 40}ms` }">
          <RouterLink :to="{ name: 'project', params: { name: u.project } }" @click="play('go')">
            <span class="face" :class="u.agent" aria-hidden="true"><i /><i /></span>
            <div><strong>{{ u.project }} <em>{{ AGENTS[u.agent] }}</em></strong><p>{{ u.prompt || "Working" }}</p></div>
            <time>{{ ago(u.last) }}</time>
          </RouterLink>
        </li>
        <li v-if="!updates.length" key="none"><p>No agent activity in the last 28 days.</p></li>
      </template>
    </TransitionGroup>
    <button type="button" role="switch" :aria-checked="focus" @click="toggle">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" /></svg>
      Focus<small v-if="focus && updates.length">{{ updates.length }} quiet</small><b aria-hidden="true" />
    </button>
  </aside>
</template>

<style scoped>
.tray { position: fixed; right: 22px; bottom: 22px; z-index: 15; width: min(360px, calc(100vw - 32px)); padding: 7px; border-radius: 24px; transition: width .35s cubic-bezier(.2, .9, .3, 1); background: rgba(9, 5, 6, .86); border: 1px solid var(--line); -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px); }
.tray.quiet:not(:has(.check)) { width: 236px; }
ul { display: grid; grid-template-columns: minmax(0, 1fr); gap: 6px; } ul:not(:empty) { margin-bottom: 6px; }
li { background: #1a1213; border-radius: 17px; padding: 11px 13px; }
li a { display: flex; align-items: center; gap: 12px; }
li div { min-width: 0; flex: 1; }
strong { font-weight: 500; display: block; } em { font-style: normal; color: var(--soft); font-size: 12px; margin-left: 4px; }
li p { color: var(--soft); font-size: 13px; } li a p { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
time { color: var(--soft); font-size: 12px; align-self: start; margin-top: 2px; white-space: nowrap; }
.check { border: 1px solid var(--blood); }
.face { width: 34px; height: 34px; flex: none; display: flex; justify-content: center; align-items: center; gap: 4px; border-radius: 12px; background: var(--red); }
.face.codex { border-radius: 50%; background: #eadfdb; } .face.agy { border-radius: 60% 40% 55% 45%; background: #8c5a57; }
.face i { width: 4px; height: 9px; border-radius: 3px; background: #140607; rotate: 10deg; }
button { width: 100%; display: flex; align-items: center; gap: 10px; padding: 10px 11px 10px 14px; border-radius: 17px; background: #1a1213; font-weight: 500; }
button small { white-space: nowrap; color: var(--soft); font-weight: 400; font-size: 13px; }
b { margin-left: auto; width: 44px; height: 26px; border-radius: 13px; background: #3b2b2c; position: relative; transition: background .25s; }
b::after { content: ""; position: absolute; left: 3px; top: 3px; width: 20px; height: 20px; border-radius: 50%; background: var(--ink); transition: translate .45s var(--spring); }
[aria-checked=true] b { background: var(--red); } [aria-checked=true] b::after { translate: 18px; }
.note-enter-active, .note-leave-active, .note-move { transition: transform .45s var(--spring), opacity .25s; }
.note-enter-from, .note-leave-to { opacity: 0; transform: translateY(26px) scale(.94); }
.note-leave-active { position: absolute; left: 7px; right: 7px; }
@media (max-width: 640px) { .tray { right: 16px; bottom: 16px; max-height: 70dvh; overflow: auto; }
  .tray.quiet:not(:has(.check)) { width: 158px; } .quiet button small { display: none; } }
</style>
