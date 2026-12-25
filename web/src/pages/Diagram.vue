<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";
import { onBeforeRouteLeave, useRouter } from "vue-router";
import { getDiagram, putDiagram } from "../files.js";
import { play } from "../sound.js";

window.EXCALIDRAW_ASSET_PATH = `${location.origin}/`; // the editor's fonts come from Overture
const props = defineProps({ name: { type: String, required: true }, root: { type: Number, required: true }, path: { type: String, required: true } });
const router = useRouter();
const file = computed(() => ({ root: props.root, path: props.path }));
const title = computed(() => props.path.split("/").pop().replace(/\.[^.]+$/, ""));
const back = { name: "project", params: { name: props.name }, query: { tab: "design" } };

const box = ref(null);
const state = ref("Opening");
const problem = ref("");
const conflict = ref(false);
const image = ref("");
const waiting = shallowRef(null); // reads the latest drawing that is not saved yet
let version = "";
let timer = 0;
let saving = null;
let close = () => {};
let gone = false;

async function open() {
  close();
  close = () => {};
  waiting.value = null;
  problem.value = "";
  conflict.value = false;
  state.value = "Opening";
  try {
    const [found, { openEditor }] = await Promise.all([getDiagram(props.name, file.value), import("../excalidraw.js")]);
    if (gone) return;
    if (found.image) {
      image.value = URL.createObjectURL(found.image);
      state.value = "View only";
      return;
    }
    version = found.version;
    close = openEditor(box.value, { scene: found.scene, name: title.value, onEdit: edited });
    state.value = "Saved";
  } catch (error) {
    if (!gone) { state.value = ""; problem.value = error.message; }
  }
}
function edited(read) {
  waiting.value = read;
  if (conflict.value) return;
  state.value = "Editing";
  clearTimeout(timer);
  timer = setTimeout(save, 700);
}
async function save() {
  clearTimeout(timer);
  await saving;
  const read = waiting.value;
  if (!read || conflict.value) return;
  saving = (async () => {
    try {
      version = await putDiagram(props.name, file.value, read(), version);
      if (waiting.value === read) { waiting.value = null; state.value = "Saved"; }
      problem.value = "";
    } catch (error) {
      if (!problem.value) play("error");
      state.value = "Not saved";
      problem.value = error.message;
      conflict.value = error.code === 409;
    }
  })();
  await saving;
}
async function keepMine() {
  try {
    ({ version } = await getDiagram(props.name, file.value));
    conflict.value = false;
    await save();
  } catch (error) {
    problem.value = error.message;
  }
}

const warn = (event) => { if (waiting.value) event.preventDefault(); };
onMounted(() => { open(); addEventListener("beforeunload", warn); });
let leaving = false;
onBeforeRouteLeave(async () => {
  if (leaving) return true;
  await save();
  return !waiting.value; // stay when the last change could not be saved
});
function discard() {
  leaving = true;
  router.push(back);
}
onBeforeUnmount(() => {
  gone = true;
  close();
  removeEventListener("beforeunload", warn);
  if (image.value) URL.revokeObjectURL(image.value);
});
</script>

<template>
  <div class="editor">
    <header>
      <RouterLink :to="back" aria-label="Back to the project" @click="play('go')">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5m7-7-7 7 7 7" /></svg>
        {{ name }}
      </RouterLink>
      <h1 :title="path">{{ title }}</h1>
      <p role="status" :class="{ bad: state === 'Not saved' }">{{ state }}</p>
    </header>
    <div v-if="problem" class="problem" role="alert">
      <p>{{ problem }}</p>
      <template v-if="conflict">
        <button type="button" @click="open">Open the version on disk</button>
        <button type="button" @click="keepMine">Keep my version</button>
      </template>
      <template v-else-if="waiting">
        <button type="button" @click="save">Try again</button>
        <button type="button" @click="discard">Leave without saving</button>
      </template>
    </div>
    <img v-if="image" :src="image" :alt="title">
    <div v-show="!image" ref="box" class="canvas" />
  </div>
</template>

<style scoped>
.editor { position: fixed; inset: 0; display: flex; flex-direction: column; background: light-dark(#f6eae8, #000); }
header { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 16px; padding: 11px 18px; border-bottom: 1px solid var(--line); }
header a { display: flex; align-items: center; gap: 9px; color: var(--soft); min-width: 0; white-space: nowrap; overflow: hidden; } header a:hover { color: var(--ink); }
h1 { font-size: 16px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
header p { text-align: right; color: var(--soft); font-size: 13.5px; } .bad { color: var(--red); }
.problem { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 8px 14px; padding: 10px 18px; background: light-dark(#dcc5c2, #2a0709); }
.problem button { padding: 5px 13px; border: 1px solid light-dark(rgba(65, 16, 16, .375), rgba(255, 228, 224, .3)); border-radius: 99px; font-size: 14px; } .problem button:hover { border-color: var(--red); }
.canvas { flex: 1; min-height: 0; }
img { flex: 1; min-height: 0; object-fit: contain; padding: 24px; }
.canvas :deep(.excalidraw.theme--dark) {
  --color-primary: #ff8d8f; --color-primary-darker: #ff7a7d; --color-primary-darkest: #ffb1b1; --color-primary-hover: #ffa2a3; --color-primary-light: #4d0b10;
  --color-surface-primary-container: #5c0d13; --color-on-primary-container: #ffe2e0; --color-selection: #ff7a7d; --color-brand-hover: #ffa2a3; --color-brand-active: #ff7a7d;
  --island-bg-color: #140b0c; --color-surface-lowest: #140b0c; --color-surface-low: #1d1112; --color-surface-mid: #241617; --color-surface-high: #2c1b1c; --popup-bg-color: #140b0c;
  --default-bg-color: #0a0506;
}
.canvas :deep(.excalidraw:not(.theme--dark)) {
  --color-primary: #a30f19; --color-primary-darker: #8a0a12; --color-primary-darkest: #6e060d; --color-primary-hover: #8a0a12; --color-primary-light: #dcc5c2;
  --color-surface-primary-container: #dcc5c2; --color-on-primary-container: #5a070c; --color-selection: #c4161f; --color-brand-hover: #8a0a12; --color-brand-active: #6e060d;
  --color-surface-lowest: #f6eae8; --color-surface-low: #e6cfcc; --color-surface-mid: #e1cac6; --color-surface-high: #d8c1be; --island-bg-color: #f6eae8;
}
/* The light theme shows a white drawing on blush. The file keeps its own colours. */
.canvas :deep(.excalidraw:not(.theme--dark)) { background: #f7eae7; }
.canvas :deep(.excalidraw:not(.theme--dark) canvas) { mix-blend-mode: multiply; }
.canvas :deep(.excalidraw) { --ui-font: "Geist Variable", sans-serif; }
</style>
