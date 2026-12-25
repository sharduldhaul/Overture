<script>
import { reactive } from "vue";
// Kept outside the component, so results are still here after a look at another tab.
const kept = reactive(new Map());
</script>

<script setup>
// Drop files here, or choose them, to add them to one folder of a project.
// After Inspira UI's File Upload (MIT, see INSPIRA-UI-LICENSE).
import { computed, ref } from "vue";
import { UPLOAD_LIMIT, bytes, isPicture, putFile } from "../files.js";
import { reducedMotion } from "../motion.js";
import { play } from "../sound.js";
import UploadPicture from "./UploadPicture.vue";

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
const showing = ref(null); // the picture on the card
const listed = computed(() => rows.value.filter((r) => r !== showing.value));
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
const kinds = props.only ? "Excalidraw, PNG, JPG or SVG" : "any kind of file";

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
        row.began = performance.now();
        await putFile(props.project, { root: row.root, path: path(name) }, row.file, (sent) => {
          row.sent = sent;
          row.speed = sent / Math.max(1, performance.now() - row.began) * 1000;
        });
        row.speed ||= row.file.size / Math.max(1, performance.now() - row.began) * 1000;
        Object.assign(row, { state: "done", sent: row.file.size, name, note: "Added" });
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
/** Send a file. A picture develops on the card meanwhile, slowly enough to be seen. */
async function present(row, count) {
  if (!isPicture(row.name)) return send(row);
  row.pace = reducedMotion() ? 0 : count > 1 ? 700 : 1700;
  showing.value = row;
  const [added] = await Promise.all([send(row), wait(row.pace)]);
  if (!added && showing.value === row) showing.value = null; // the list says what went wrong
  return added;
}
async function add(files) {
  const fresh = files.map((file) => {
    const wrong = props.only && !props.only(file.name) ? props.hint : file.size > UPLOAD_LIMIT ? `This file is over ${bytes(UPLOAD_LIMIT)}.` : "";
    return reactive({ key: `${Date.now()}-${key++}`, file, name: file.name, next: 1, root: props.root, folder: props.folder, state: wrong ? "failed" : "busy", note: wrong || "Adding", sent: 0, speed: 0 });
  });
  let finished = 0; // long lists drop their oldest finished rows
  rows.value = [...fresh, ...rows.value].filter((r) => r.state === "busy" || ++finished <= 30);
  const added = [];
  // One at a time, so many large files do not crowd each other out.
  for (const row of fresh) if (row.state === "busy") added.push(await present(row, fresh.length));
  finish(added.filter(Boolean), added.length === fresh.length && added.every(Boolean));
  const last = showing.value;
  if (last && fresh.includes(last)) wait(2200).then(() => { if (showing.value === last) showing.value = null; });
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
    <div class="card" :class="{ over }" @dragenter.prevent="over = true" @dragover.prevent="over = true" @dragleave="over = $event.currentTarget.contains($event.relatedTarget)" @drop.prevent.stop="take($event.dataTransfer)">
      <Transition name="swap" mode="out-in">
        <UploadPicture v-if="showing" :key="showing.key" :row="showing" :label="label" @unreadable="showing = null" />
        <button v-else type="button" class="zone" @click="picker.click()">
          <span class="tile" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 15.5V4m0 0L7.5 8.5M12 4l4.5 4.5M4 14.5v3A2.5 2.5 0 0 0 6.5 20h11a2.5 2.5 0 0 0 2.5-2.5v-3" /></svg></span>
          <strong>{{ over ? "Let go to upload" : only ? "Drop an image to upload" : "Drop a file to upload" }}</strong>
          <span class="soft">or <u>browse</u> · {{ kinds }}, up to {{ bytes(UPLOAD_LIMIT) }}</span>
          <span class="soft">Adds to {{ label }}</span>
        </button>
      </Transition>
    </div>
    <input ref="picker" type="file" multiple hidden @change="pick">
    <TransitionGroup v-if="listed.length" name="row" tag="ul" aria-live="polite">
      <li v-for="r in listed" :key="r.key" :class="r.state">
        <span class="name">{{ r.name }}</span><span v-if="r.file" class="soft num">{{ bytes(r.file.size) }}</span>
        <span class="note">{{ r.note }}<button v-if="r.state === 'taken'" type="button" @click="again(r)">Keep both</button></span>
        <b aria-hidden="true" />
      </li>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.upload { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
.card { width: min(620px, 100%); margin: 0 auto; padding: 11px; border-radius: 30px; background: light-dark(#f6eae8, #150c0d); box-shadow: 0 1px 2px light-dark(rgba(87, 40, 38, .14), rgba(0, 0, 0, .5)), 0 26px 50px -18px light-dark(rgba(87, 40, 38, .32), rgba(0, 0, 0, .85)); transition: background .25s; }
.zone, .card > :deep(.picture) { width: 100%; height: 330px; border-radius: 20px; }
.zone { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; padding: 20px; text-align: center; border: 1.5px dashed light-dark(#cfa9a5, #4d3436); background: radial-gradient(circle, light-dark(rgba(101, 48, 46, .2), rgba(255, 228, 224, .13)) .9px, transparent 1.2px) 50% 50% / 13px 13px light-dark(#f1e0dd, #0c0607); transition: border-color .25s, background-color .25s; }
.zone:is(:hover, :focus-visible), .over .zone { border-color: var(--red); } .over .zone { background-color: light-dark(#ecd2ce, #1d080a); } .zone:focus-visible { border-radius: 20px; }
.zone > * { pointer-events: none; }
.tile { width: 58px; height: 58px; margin-bottom: 16px; padding: 17px; border-radius: 17px; background: light-dark(#fbf3f1, #221416); box-shadow: 0 1px 2px light-dark(rgba(87, 40, 38, .2), rgba(0, 0, 0, .6)), 0 8px 20px light-dark(rgba(87, 40, 38, .14), rgba(0, 0, 0, .5)); transition: translate .5s var(--spring); }
.tile svg { display: block; width: 100%; height: 100%; fill: none; stroke: var(--ink); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.zone:is(:hover, :focus-visible) .tile { translate: 0 -5px; } .over .tile { translate: 0 -9px; } .over .tile svg { stroke: var(--red); }
strong { font-weight: 500; font-size: 17px; letter-spacing: -.02em; } .zone .soft { font-size: 13.5px; overflow-wrap: anywhere; } u { color: var(--ink); text-underline-offset: 3px; }
.swap-enter-active, .swap-leave-active { transition: opacity .22s, scale .3s; } .swap-enter-from, .swap-leave-to { opacity: 0; scale: .985; }
ul { display: grid; gap: 6px; max-height: 250px; overflow: auto; }
li { position: relative; overflow: hidden; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 14px; padding: 10px 15px; border-radius: 14px; background: light-dark(#f6eae8, #120a0b); border: 1px solid var(--line); }
.name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } li .num { font-size: 12.5px; padding-top: 2px; }
.note { grid-column: 1 / -1; font-size: 13px; color: var(--soft); display: flex; justify-content: space-between; gap: 12px; } .taken .note, .failed .note { color: light-dark(#b5121b, #ff8d90); }
.note button { color: var(--ink); border-bottom: 1px solid var(--red); }
b { position: absolute; left: 0; bottom: 0; height: 2px; width: 100%; background: var(--red); transform-origin: left; transform: scaleX(0); opacity: 0; transition: transform .5s, opacity .5s .4s; }
.busy b { opacity: 1; transform: scaleX(.6); } .done b { transform: scaleX(1); }
.row-enter-active { transition: opacity .3s, transform .45s cubic-bezier(.3, .8, .3, 1); } .row-enter-from { opacity: 0; transform: scaleX(.7); }
</style>
