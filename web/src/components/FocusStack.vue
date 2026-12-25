<script setup>
// Recent agent updates behind a focus switch. With focus off, pointing at the switch opens the list,
// and leaving the panel closes it. Warnings always come through.
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { play } from "../sound.js";
import { AGENTS, ago, focus, projects, store } from "../store.js";

const updates = computed(() => projects.value
  .flatMap((p) => p.sessions.map((s) => ({ ...s, project: p.name })))
  .sort((a, b) => b.last - a.last).slice(0, 4));

const tray = ref(null);
const open = ref(false);
function show(value) {
  if (open.value === value || (value && focus.value)) return;
  open.value = value;
  play(value ? "open" : "close");
}
const left = (event) => { if (!tray.value.contains(event.relatedTarget)) show(false); };
const outside = (event) => { if (!tray.value?.contains(event.target)) show(false); }; // a tap elsewhere, on a phone
onMounted(() => document.addEventListener("pointerdown", outside));
onBeforeUnmount(() => document.removeEventListener("pointerdown", outside));

function toggle() {
  if (!focus.value && !open.value) { show(true); return; } // a phone cannot point, so the first tap opens the list
  focus.value = !focus.value;
  open.value = !focus.value;
  play(focus.value ? "on" : "off");
}
</script>

<template>
  <aside ref="tray" class="tray" :class="{ quiet: !open }" aria-label="Updates" @pointerleave="show(false)" @focusout="left" @keydown.esc="show(false)">
    <ul v-if="store.data.warnings.length" class="checks">
      <li v-for="w in store.data.warnings.slice(0, 3)" :key="w" class="check"><div><strong>Check this</strong><p>{{ w }}</p></div></li>
    </ul>
    <!-- The list keeps its size and the panel uncovers it, so nothing jumps or overshoots. -->
    <div class="fold" :inert="!open">
      <ul>
        <li v-for="(u, i) in updates" :key="u.project + u.agent + u.last" :style="{ '--i': updates.length - 1 - i }">
          <RouterLink :to="{ name: 'project', params: { name: u.project } }" @click="play('go')">
            <span class="face" :class="u.agent" aria-hidden="true"><i /><i /></span>
            <div><strong>{{ u.project }} <em>{{ AGENTS[u.agent] }}</em></strong><p>{{ u.prompt || "Working" }}</p></div>
            <time>{{ ago(u.last) }}</time>
          </RouterLink>
        </li>
        <li v-if="!updates.length"><p>No agent activity in the last 28 days.</p></li>
      </ul>
    </div>
    <button type="button" role="switch" :aria-checked="focus" @pointerenter="$event.pointerType === 'mouse' && show(true)" @focus="$event.target.matches(':focus-visible') && show(true)" @click="toggle">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" /></svg>
      Focus<small v-if="!open && updates.length">{{ updates.length }} {{ focus ? "quiet" : updates.length === 1 ? "update" : "updates" }}</small><b aria-hidden="true" />
    </button>
  </aside>
</template>

<style scoped>
.tray { --ease: cubic-bezier(.3, .8, .3, 1); --open: min(360px, 100vw - 32px); position: fixed; right: 22px; bottom: 22px; z-index: 15; width: var(--open); padding: 7px; border-radius: 24px; transition: width .45s var(--ease); background: light-dark(rgba(246, 234, 232, .9), rgba(9, 5, 6, .86)); border: 1px solid var(--line); -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px); }
.tray.quiet:not(:has(.check)) { width: 248px; }
ul { display: grid; grid-template-columns: minmax(0, 1fr); gap: 6px; padding-bottom: 6px; }
.fold { display: grid; grid-template-rows: 1fr; justify-items: end; overflow: hidden; border-radius: 17px 17px 0 0; transition: grid-template-rows .45s var(--ease); }
.fold ul { width: calc(var(--open) - 16px); min-height: 0; align-content: end; }
.fold li { transition: opacity .3s ease-out, transform .45s var(--ease); transition-delay: calc(var(--i) * 35ms); }
.quiet .fold { grid-template-rows: 0fr; } .quiet .fold ul { padding: 0; overflow: hidden; }
.quiet .fold li { opacity: 0; transform: translateY(14px); transition-delay: 0s; transition-duration: .16s, .45s; }
li { background: light-dark(#ead2cf, #1a1213); border-radius: 17px; padding: 11px 13px; }
li a { display: flex; align-items: center; gap: 12px; }
li div { min-width: 0; flex: 1; }
strong { font-weight: 500; display: block; } em { font-style: normal; color: var(--soft); font-size: 12px; margin-left: 4px; }
li p { color: var(--soft); font-size: 13px; } li a p { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
time { color: var(--soft); font-size: 12px; align-self: start; margin-top: 2px; white-space: nowrap; }
.check { border: 1px solid var(--blood); }
.face { width: 34px; height: 34px; flex: none; display: flex; justify-content: center; align-items: center; gap: 4px; border-radius: 12px; background: var(--red); }
.face.codex { border-radius: 50%; background: light-dark(#5c3937, #eadfdb); } .face.agy { border-radius: 60% 40% 55% 45%; background: light-dark(#a96f6b, #8c5a57); }
.face.codex i { background: light-dark(#e7cfcc, #140607); } .face i { width: 4px; height: 9px; border-radius: 3px; background: #140607; rotate: 10deg; }
button { width: 100%; display: flex; align-items: center; gap: 10px; padding: 10px 11px 10px 14px; border-radius: 17px; background: light-dark(#ead2cf, #1a1213); font-weight: 500; }
button small { white-space: nowrap; color: var(--soft); font-weight: 400; font-size: 13px; }
b { margin-left: auto; width: 44px; height: 26px; border-radius: 13px; background: light-dark(#cbb4b1, #3b2b2c); position: relative; transition: background .25s; }
b::after { content: ""; position: absolute; left: 3px; top: 3px; width: 20px; height: 20px; border-radius: 50%; background: var(--pale); transition: translate .3s var(--ease); }
[aria-checked=true] b { background: var(--red); } [aria-checked=true] b::after { translate: 18px; }
@media (max-width: 640px) { .tray { right: 16px; bottom: 16px; max-height: 70dvh; overflow: auto; }
  .tray.quiet:not(:has(.check)) { width: 158px; } .quiet button small { display: none; } }
</style>
