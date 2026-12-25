<script setup>
// A search button that opens into a bar when pointed at. The glow is after Inspira UI's
// Halo Search (MIT, see INSPIRA-UI-LICENSE).
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { getTree } from "../files.js";
import { play } from "../sound.js";
import { AGENTS, ago, projects, store } from "../store.js";

const route = useRoute();
const router = useRouter();
const box = ref(null);
const field = ref(null);
const open = ref(false);
const text = ref("");
const at = ref(0);
const query = computed(() => text.value.trim().toLowerCase());

// Inside a project, its file names can be searched too. They are read again each time search opens.
const here = computed(() => (projects.value.some((p) => p.name === route.params.name) ? route.params.name : null));
const files = ref({ name: null, list: [] });
async function readFiles() {
  const name = here.value;
  if (!name) return;
  if (files.value.name !== name) files.value = { name, list: [] }; // otherwise the last list stays until the new one is here
  try {
    const list = [];
    const visit = (node, id) => {
      if (node.children) node.children.forEach((c) => visit(c, `${id}/${c.name}`));
      else list.push(id);
    };
    (await getTree(name)).roots.forEach((r) => r.children.forEach((c) => visit(c, `${r.root}/${c.name}`)));
    if (files.value.name === name) files.value = { name, list };
  } catch { /* search still finds everything else */ }
}
watch(here, () => { files.value = { name: null, list: [] }; });

const project = (name, tab) => ({ name: "project", params: { name }, query: tab ? { tab } : {} });
const everything = computed(() => {
  if (!open.value) return [];
  const found = [["/projects", "Projects"], ["/activity", "Activity"], ["/time", "Time and tasks"]]
    .map(([to, title]) => ({ kind: "Page", title, note: "", to }));
  for (const p of projects.value) {
    found.push({ kind: "Project", title: p.name, note: p.objective || p.next?.text || "", to: project(p.name) });
    for (const s of p.sessions) if (s.prompt) found.push({ kind: "Session", title: s.prompt, note: `${p.name}, ${AGENTS[s.agent]}, ${ago(s.last)}`, to: project(p.name, "sessions") });
  }
  for (const t of store.data.tasks) {
    const known = projects.value.some((p) => p.name === t.project);
    found.push({ kind: "Task", title: t.text, note: t.project || "", to: known ? project(t.project, "tasks") : "/time" });
  }
  for (const id of files.value.list) {
    const path = id.slice(id.indexOf("/") + 1);
    found.push({ kind: "File", title: path.split("/").pop(), note: path, to: { ...project(files.value.name), query: { tab: "files", file: id } } });
  }
  return found;
});
const ORDER = ["Page", "Project", "Task", "File", "Session"];
const results = computed(() => {
  const q = query.value;
  if (!q) return [];
  const count = {};
  return everything.value
    .map((r) => {
      const title = r.title.toLowerCase();
      const rank = title.startsWith(q) ? 0 : title.includes(` ${q}`) ? 1 : title.includes(q) ? 2 : r.note.toLowerCase().includes(q) ? 3 : 9;
      return { ...r, rank };
    })
    .filter((r) => r.rank < 9)
    .sort((a, b) => a.rank - b.rank || ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind) || a.title.length - b.title.length)
    .filter((r) => (count[r.kind] = (count[r.kind] ?? 0) + 1) <= 4)
    .slice(0, 8);
});
watch(query, () => { at.value = 0; });

let timer = 0;
let hovered = -1e9;
function press() {
  if (!open.value) show();
  else if (query.value) go(results.value[at.value]);
  else if (performance.now() - hovered > 500) hide(); // a click just after hovering means "open"
}
async function show() {
  clearTimeout(timer);
  if (!open.value) { open.value = true; play("open"); readFiles(); }
  await nextTick();
  field.value.focus({ preventScroll: true });
}
function hide() {
  clearTimeout(timer);
  if (!open.value) return;
  open.value = false;
  text.value = "";
  field.value.blur();
  play("close");
}
const typing = () => document.activeElement?.matches("input, textarea, [contenteditable=true]") && document.activeElement !== field.value;
function enter(event) {
  clearTimeout(timer);
  if (event.pointerType !== "mouse" || open.value || typing()) return;
  timer = setTimeout(() => { hovered = performance.now(); show(); }, 90); // passing over it does nothing
}
function leave(event) {
  clearTimeout(timer);
  if (event.pointerType === "mouse" && open.value && !text.value) timer = setTimeout(hide, 450);
}
function go(result) {
  if (!result) return;
  router.push(result.to);
  hide();
  play("go");
}
function move(step) {
  if (results.value.length) at.value = (at.value + step + results.value.length) % results.value.length;
}
function shortcut(event) {
  const slash = event.key === "/" && !event.metaKey && !event.ctrlKey && !event.altKey && !typing() && document.activeElement !== field.value;
  if (!slash && !(event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey))) return;
  if (document.querySelector("dialog[open]")) return;
  event.preventDefault();
  show();
}
const outside = (event) => { if (open.value && !box.value.contains(event.target)) hide(); };
onMounted(() => { addEventListener("keydown", shortcut); addEventListener("pointerdown", outside); });
onBeforeUnmount(() => { clearTimeout(timer); removeEventListener("keydown", shortcut); removeEventListener("pointerdown", outside); });
</script>

<template>
  <div ref="box" class="search" :class="{ open }" role="search" @pointerenter="enter" @pointerleave="leave" @focusout="(e) => { if (e.relatedTarget && !box.contains(e.relatedTarget)) hide(); }">
    <div class="shape">
      <span class="halo glow" aria-hidden="true" /><span class="halo ring" aria-hidden="true" />
      <div class="bar">
        <input ref="field" v-model="text" type="text" :tabindex="open ? 0 : -1" autocomplete="off" spellcheck="false" :placeholder="here ? `Search, with files in ${here}` : 'Search projects and tasks'"
          aria-label="Search" role="combobox" aria-controls="found" :aria-expanded="results.length > 0" :aria-activedescendant="results.length ? `found-${at}` : undefined"
          @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.enter="go(results[at])" @keydown.esc="hide">
        <button type="button" :aria-label="open ? 'Close search' : 'Search'" title="Search ( / )" @click="press">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4.5 4.5" /></svg>
        </button>
      </div>
      <div v-if="open && query" class="panel">
        <ul id="found" role="listbox" aria-label="Results">
          <li v-for="(r, i) in results" :id="`found-${i}`" :key="i" role="option" :aria-selected="i === at" @pointermove="at = i" @mousedown.prevent @click="go(r)">
            <span class="title">{{ r.title }}</span><span class="soft kind">{{ r.kind }}</span><span v-if="r.note" class="soft note">{{ r.note }}</span>
          </li>
        </ul>
        <p v-if="!results.length" class="soft none" role="status">Nothing matches “{{ text.trim() }}”.</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.search { position: relative; width: 36px; height: 36px; transition: width .45s cubic-bezier(.3, .8, .3, 1); }
.search.open { width: 320px; }
.shape { position: absolute; top: 0; right: 0; width: 100%; height: 36px; }
.bar { position: absolute; inset: 0; display: flex; align-items: center; border-radius: 12px; overflow: hidden; background: transparent; transition: background .3s; }
.open .bar { background: light-dark(#f6eae8, #070304); }
input { flex: 1; min-width: 0; width: 0; height: 100%; background: none; border: 0; outline: none; padding: 0; opacity: 0; transition: opacity .25s; }
.open input { padding-left: 14px; opacity: 1; } input::placeholder { color: light-dark(#845e5b, #92827f); }
button { flex: none; width: 36px; height: 36px; display: grid; place-items: center; color: var(--soft); transition: color .2s; }
button:hover, .open button { color: var(--ink); } button:focus-visible { outline-offset: -3px; border-radius: 12px; }
.halo { position: absolute; border-radius: 14px; overflow: hidden; opacity: 0; transition: opacity .4s; pointer-events: none; }
.open .halo { opacity: 1; } .open .glow { opacity: .55; }
.ring { inset: -1.5px; } .glow { inset: -9px; border-radius: 22px; filter: blur(13px); }
.halo::before { content: ""; position: absolute; left: 50%; top: 50%; width: 420px; height: 420px; margin: -210px; rotate: 60deg; transition: rotate 1.8s cubic-bezier(.2, .7, .2, 1);
  background: conic-gradient(light-dark(#d3bcb9, #2a1214), var(--red) 6%, light-dark(#d3bcb9, #2a1214) 16%, light-dark(#d3bcb9, #2a1214) 50%, light-dark(#ff5a50, #ff9a8f) 57%, var(--blood) 62%, light-dark(#d3bcb9, #2a1214) 70%); }
.open .halo::before { rotate: 250deg; } .search:focus-within.open .halo::before { rotate: 430deg; transition-duration: 3.2s; }
.panel { position: absolute; top: 46px; right: 0; width: max(100%, 380px); padding: 6px; border-radius: 18px; background: light-dark(#f6eae8, #0c0607); border: 1px solid var(--line); box-shadow: 0 24px 60px light-dark(rgba(87, 40, 38, .2), rgba(0, 0, 0, .6)); animation: drop .22s ease-out; }
li { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 14px; padding: 9px 12px; border-radius: 12px; }
li[aria-selected=true] { background: light-dark(rgba(181, 18, 27, .16), rgba(138, 10, 18, .5)); } li[aria-selected=true] .soft { color: light-dark(#684441, #d8c4c1); }
.title, .note { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .note { grid-column: 1 / -1; font-size: 13px; } .kind { font-size: 13px; }
.none { padding: 10px 12px; overflow-wrap: anywhere; }
@keyframes drop { from { opacity: 0; transform: translateY(-6px); } }
@media (max-width: 860px) {
  .search.open { width: 36px; z-index: 2; } .shape { transition: width .4s cubic-bezier(.3, .8, .3, 1); }
  .open .shape { right: -46px; width: calc(100vw - 32px); } .panel { width: 100%; }
}
</style>
