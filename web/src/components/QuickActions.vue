<script setup>
// A plus button that blurs the page and lifts a row of action cards into view.
import { computed, nextTick, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import ThemePull from "./ThemePull.vue";
import { play } from "../sound.js";
import { projects, refresh } from "../store.js";

const route = useRoute();
const router = useRouter();
const dialog = ref(null);
const shown = ref(false);
const message = ref("");
const project = computed(() => projects.value.find((p) => p.name === route.params.name) ?? projects.value[0]);
const resume = computed(() => project.value?.sessions.find((s) => s.resume)?.resume);

async function open() {
  message.value = "";
  dialog.value.showModal();
  await nextTick();
  requestAnimationFrame(() => { shown.value = true; });
  play("open");
}
function close() {
  shown.value = false;
  play("close");
  setTimeout(() => dialog.value?.close(), 240);
}
async function copy(text, done) {
  try {
    await navigator.clipboard.writeText(text);
    message.value = done;
    play("done");
  } catch {
    message.value = "Your browser blocked copying. Allow clipboard access and try again.";
    play("error");
  }
}
const actions = computed(() => [
  resume.value && {
    title: `Resume ${project.value.name}`, note: "Copies the command that reopens the latest session",
    run: () => copy(resume.value, "Copied. Paste it in a terminal."),
  },
  project.value?.folder && {
    title: "Ask for a status", note: `Copies a request to bring STATUS.md up to date in ${project.value.name}`,
    run: () => copy(`Update STATUS.md in ${project.value.folder}. Use three headings: Objective (one sentence), Next (the first open item is the very next step) and Blockers. Base it on the current code, the git log and our recent work. Show me the result before committing.`,
      "Copied. Paste it to any agent."),
  },
  project.value?.folder && {
    title: "Draw a diagram", note: `Starts a new one in ${project.value.name}`,
    run: () => { close(); router.push({ name: "project", params: { name: project.value.name }, query: { tab: "design", new: 1 } }); },
  },
  {
    title: "Find a project", note: "Opens the list with a filter",
    run: () => { close(); router.push({ name: "projects", query: { view: "list" } }); },
  },
  {
    title: "Refresh", note: "Reads your logs, tasks and time again",
    run: async () => { message.value = "Refreshing."; await refresh(); message.value = "Up to date."; play("done"); },
  },
].filter(Boolean));
</script>

<template>
  <ThemePull />
  <button type="button" class="plus" aria-label="Quick actions" aria-haspopup="dialog" @click="open">
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
  </button>
  <dialog ref="dialog" :class="{ shown }" aria-label="Quick actions" @cancel.prevent="close" @click.self="close">
    <ul>
      <li v-for="(a, i) in actions" :key="a.title" :style="{ transitionDelay: shown ? `${i * 45}ms` : '0ms' }">
        <button type="button" @click="a.run" @pointerenter="play('hover')"><strong>{{ a.title }}</strong><span>{{ a.note }}</span></button>
      </li>
    </ul>
    <p role="status">{{ message }}</p>
    <button type="button" class="plus in" aria-label="Close" @click="close">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
    </button>
  </dialog>
</template>

<style scoped>
.plus { position: fixed; left: 21px; bottom: 21px; z-index: 15; width: 50px; height: 50px; border-radius: 50%; display: grid; place-items: center; color: var(--pale); background: var(--blood); transition: background .2s, scale .4s var(--spring), rotate .5s var(--spring); }
.plus:hover { background: #a81620; scale: 1.06; }
dialog { position: fixed; inset: 0; width: 100vw; height: 100dvh; max-width: none; max-height: none; border: 0; padding: 24px; color: inherit; background: transparent; place-content: center; justify-items: center; gap: 26px; }
dialog[open] { display: grid; }
dialog::backdrop { background: light-dark(rgba(229, 206, 202, .6), rgba(3, 1, 1, .55)); -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); opacity: 0; transition: opacity .24s; }
dialog.shown::backdrop { opacity: 1; }
ul { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 204px); gap: 14px; }
li { opacity: 0; transform: translateY(70px) scale(.94); transition: transform .55s var(--spring), opacity .24s; }
.shown li { opacity: 1; transform: none; }
li button { width: 100%; height: 210px; padding: 20px; border-radius: 24px; border: 1px solid var(--line); background: light-dark(#f6eae8, #110a0b); text-align: left; display: flex; flex-direction: column; justify-content: space-between; transition: background .2s, border-color .2s, translate .35s var(--spring); }
li button:hover, li button:focus-visible { background: linear-gradient(160deg, light-dark(#d6bab6, #4d090e), light-dark(#f6eae8, #1a0709)); border-color: var(--blood); translate: 0 -6px; }
strong { font-size: 21px; font-weight: 500; line-height: 1.15; letter-spacing: -.03em; overflow-wrap: anywhere; }
li span { color: var(--soft); font-size: 14px; } li button:hover span { color: var(--ink); }
dialog p { min-height: 24px; text-align: center; }
.in { rotate: 0deg; } .shown .in { rotate: 45deg; }
@media (max-width: 1080px) { ul { grid-auto-flow: row; grid-template-columns: repeat(2, minmax(0, 220px)); } li button { height: 164px; padding: 16px; } strong { font-size: 18px; } }
@media (max-width: 640px) { .plus { left: 16px; bottom: 16px; width: 46px; height: 46px; } }
</style>
