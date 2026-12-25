<script>
import { reactive } from "vue";
// Kept outside the component, so results are still here after a look at another tab.
const kept = reactive(new Map());
</script>

<script setup>
// Drop files here, or choose them, to add them to one folder of a project.
// After Inspira UI's File Upload (MIT, see INSPIRA-UI-LICENSE).
import { computed, ref } from "vue";
import { UPLOAD_LIMIT, bytes, putFile } from "../files.js";
import { play } from "../sound.js";

const props = defineProps({
  project: { type: String, required: true },
  root: { type: Number, required: true },
  folder: { type: String, required: true }, // inside the root; "" is the root itself
  label: { type: String, required: true },
  only: { type: Function, default: null }, // (name) => false for files that do not belong here
  hint: { type: String, default: "" },
});
const emit = defineEmits(["added"]);
const picker = ref(null);
const over = ref(false);
const place = `${props.only ? "design" : "files"}/${props.project}`;
kept.set(place, (kept.get(place) ?? []).filter((r) => r.state !== "done"));
const rows = computed({ get: () => kept.get(place), set: (list) => kept.set(place, list) });
let key = 0;

/** photo.png, photo-2.png, photo-3.png */
const numbered = (name, n) => (n < 2 ? name : name.replace(/(\.[^.]*)?$/, (ending) => `-${n}${ending}`));

async function send(row) {
  row.state = "busy";
  if (props.only && /\.excalidraw$/i.test(row.file.name)) {
    const scene = await row.file.text().then(JSON.parse).catch(() => null);
    if (scene?.type !== "excalidraw" || !Array.isArray(scene.elements)) {
      Object.assign(row, { state: "failed", note: "This is not an Excalidraw file." });
      return null;
    }
  }
  const path = (name) => (row.folder ? `${row.folder}/${name}` : name);
  try {
    for (let n = row.next; ; n += 1) {
      const name = numbered(row.file.name, n);
      try {
        await putFile(props.project, { root: row.root, path: path(name) }, row.file);
        Object.assign(row, { state: "done", name, note: "Added" });
        return { root: row.root, path: path(name) };
      } catch (error) {
        if (error.code !== 409 || row.next < 2 || n > 50) throw error;
      }
    }
  } catch (error) {
    Object.assign(row, { state: error.code === 409 ? "taken" : "failed", note: error.message, next: 2 });
    return null;
  }
}
async function add(files) {
  const fresh = files.map((file) => {
    const wrong = props.only && !props.only(file.name) ? props.hint : file.size > UPLOAD_LIMIT ? `This file is over ${bytes(UPLOAD_LIMIT)}.` : "";
    return reactive({ key: `${Date.now()}-${key++}`, file, name: file.name, next: 1, root: props.root, folder: props.folder, state: wrong ? "failed" : "busy", note: wrong || "Adding" });
  });
  let finished = 0; // long lists drop their oldest finished rows
  rows.value = [...fresh, ...rows.value].filter((r) => r.state === "busy" || ++finished <= 30);
  const added = [];
  // One at a time, so many large files do not crowd each other out.
  for (const row of fresh) if (row.state === "busy") added.push(await send(row));
  finish(added.filter(Boolean), added.length === fresh.length && added.every(Boolean));
}
async function again(row) {
  const added = await send(row);
  finish(added ? [added] : [], Boolean(added));
}
function finish(added, well) {
  play(well ? "done" : "error");
  if (added.length) emit("added", added);
}
/** Files from a drop. Folders cannot be read this way, so they are named and skipped. */
function take(transfer) {
  over.value = false;
  const files = [];
  for (const item of transfer.items) {
    if (item.kind !== "file") continue;
    const file = item.getAsFile();
    if (item.webkitGetAsEntry?.()?.isDirectory) rows.value.unshift({ key: `${Date.now()}-${key++}`, file, name: file.name, state: "failed", note: "Folders cannot be added. Drop the files inside it." });
    else if (file) files.push(file);
  }
  if (files.length) add(files);
  else if (rows.value.length) play("error");
}
function pick(event) {
  add([...event.target.files]);
  event.target.value = "";
}
defineExpose({ take });
</script>

<template>
  <div class="upload">
    <button type="button" class="zone" :class="{ over }" @click="picker.click()" @dragenter.prevent="over = true" @dragover.prevent="over = true" @dragleave="over = false" @drop.prevent.stop="take($event.dataTransfer)">
      <span class="squares" aria-hidden="true" />
      <span class="tile" aria-hidden="true"><i /><svg viewBox="0 0 24 24"><path d="M12 16V4m0 0L7 9m5-5 5 5M4 16v2.5A1.5 1.5 0 0 0 5.5 20h13a1.5 1.5 0 0 0 1.5-1.5V16" /></svg></span>
      <strong>{{ over ? "Let go to add" : "Drop files here, or choose them" }}</strong>
      <span class="soft">Adds to {{ label }}</span>
    </button>
    <input ref="picker" type="file" multiple hidden @change="pick">
    <TransitionGroup v-if="rows.length" name="row" tag="ul" aria-live="polite">
      <li v-for="r in rows" :key="r.key" :class="r.state">
        <span class="name">{{ r.name }}</span><span v-if="r.file" class="soft num">{{ bytes(r.file.size) }}</span>
        <span class="note">{{ r.note }}<button v-if="r.state === 'taken'" type="button" @click="again(r)">Keep both</button></span>
        <b aria-hidden="true" />
      </li>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.upload { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.zone { position: relative; width: 100%; min-height: 220px; flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; padding: 26px 20px; border-radius: 18px; overflow: hidden; border: 1px solid var(--line); background: light-dark(rgba(246, 234, 232, .78), rgba(5, 3, 4, .62)); transition: border-color .25s, background .25s; }
.zone:hover, .zone:focus-visible, .over { border-color: light-dark(rgba(196, 22, 31, .51), rgba(229, 56, 63, .6)); } .zone:focus-visible { border-radius: 18px; } .over { background: light-dark(#e6cfcc, #1b0608); }
.zone > * { pointer-events: none; } .zone > :not(.squares) { position: relative; }
.squares { position: absolute; inset: 0; background: conic-gradient(from 90deg at 1px 1px, transparent 90deg, light-dark(rgba(65, 16, 16, .088), rgba(255, 228, 224, .07)) 0) 50% 50% / 34px 34px; mask-image: radial-gradient(ellipse at center, #000, transparent 72%); -webkit-mask-image: radial-gradient(ellipse at center, #000, transparent 72%); }
.tile { width: 76px; height: 76px; margin-bottom: 18px; }
.tile i { position: absolute; inset: 0; border: 1px dashed var(--red); border-radius: 14px; opacity: 0; transition: opacity .3s; }
.tile svg { width: 100%; height: 100%; padding: 25px; border-radius: 14px; background: light-dark(#f6eae8, #1f1112); box-shadow: 0 12px 34px light-dark(rgba(87, 40, 38, .18), rgba(0, 0, 0, .55)); fill: none; stroke: var(--ink); stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; transition: translate .5s var(--spring); position: relative; display: block; }
.zone:is(:hover, :focus-visible, .over) .tile i { opacity: 1; } .zone:is(:hover, :focus-visible, .over) .tile svg { translate: 13px -13px; }
strong { font-weight: 500; font-size: 16px; } .zone .soft { font-size: 13.5px; overflow-wrap: anywhere; }
ul { display: grid; gap: 6px; max-height: 250px; overflow: auto; }
li { position: relative; overflow: hidden; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 14px; padding: 10px 15px; border-radius: 14px; background: light-dark(#f6eae8, #120a0b); border: 1px solid var(--line); }
.name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } li .num { font-size: 12.5px; padding-top: 2px; }
.note { grid-column: 1 / -1; font-size: 13px; color: var(--soft); display: flex; justify-content: space-between; gap: 12px; } .taken .note, .failed .note { color: light-dark(#b5121b, #ff8d90); }
.note button { color: var(--ink); border-bottom: 1px solid var(--red); }
b { position: absolute; left: 0; bottom: 0; height: 2px; width: 100%; background: var(--red); transform-origin: left; transform: scaleX(0); opacity: 0; transition: transform .5s, opacity .5s .4s; }
.busy b { opacity: 1; transform: scaleX(.6); } .done b { transform: scaleX(1); }
.row-enter-active { transition: opacity .3s, transform .45s cubic-bezier(.3, .8, .3, 1); } .row-enter-from { opacity: 0; transform: scaleX(.7); }
</style>
