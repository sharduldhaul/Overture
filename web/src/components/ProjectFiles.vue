<script setup>
import { computed, nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import FileMap from "../charts/FileMap.vue";
import { getTree } from "../files.js";
import { play } from "../sound.js";
import { ago, plural, remembered } from "../store.js";
import FilePreview from "./FilePreview.vue";
import FileTree from "./FileTree.vue";
import FileUpload from "./FileUpload.vue";
import RippleButton from "./RippleButton.vue";

const props = defineProps({ project: { type: Object, required: true } });
const VIEWS = { tree: "Tree", map: "Treemap", changes: "Changes" };
const view = remembered("files", "tree");
const measure = remembered("measure", "size");
const roots = ref(null);
const problem = ref("");
const open = ref(new Set());
const selected = ref(""); // ids look like "0/src/app.py": folder number, then path
const folder = ref("");
const target = ref(""); // the folder that uploads go to
const adding = ref(false);
const mounted = ref(false); // once opened, the upload area stays, so running uploads can finish
watch(adding, (on) => { if (on) mounted.value = true; });
const uploader = ref(null);
const route = useRoute();
const router = useRouter();
const file = computed(() => {
  const cut = selected.value.indexOf("/");
  return cut < 0 ? null : { root: Number(selected.value.slice(0, cut)), path: selected.value.slice(cut + 1) };
});

/** The nodes from a root folder down to an id, or null if part of it is missing. */
function trail(id) {
  const [first, ...names] = id.split("/");
  const path = [{ id: first, node: roots.value.find((r) => String(r.root) === first) }];
  for (const name of names) {
    const node = path.at(-1).node?.children?.find((c) => c.name === name);
    if (!node) return null;
    path.push({ id: `${path.at(-1).id}/${name}`, node });
  }
  return path[0].node ? path : null;
}
const crumbs = computed(() => trail(folder.value) ?? trail(String(roots.value[0].root)));

watch(() => props.project.name, async (name) => {
  roots.value = null;
  problem.value = "";
  try {
    const found = await getTree(name);
    if (name !== props.project.name) return;
    roots.value = found.roots;
    open.value = new Set(found.roots.map((r) => String(r.root)));
    folder.value = String(found.roots[0]?.root ?? 0);
    const main = found.roots[0];
    const readme = main?.children.find((c) => /^readme\.(md|markdown|txt)$/i.test(c.name));
    selected.value = readme ? `${main.root}/${readme.name}` : "";
    target.value = String(main?.root ?? 0);
    adding.value = false;
    fromAddress();
  } catch (error) {
    problem.value = error.message;
  }
}, { immediate: true });

/** Search opens a file here through the address: ?tab=files&file=0/src/app.py */
async function fromAddress() {
  const id = route.query.file;
  if (!id || !roots.value) return;
  if (!trail(id)) await reload(); // it may be newer than the tree
  if (trail(id)) show(id);
  router.replace({ query: { ...route.query, file: undefined } });
}
watch(() => route.query.file, fromAddress);

function toggle(id) {
  target.value = id;
  if (!open.value.delete(id)) open.value.add(id);
}
function pick(id) {
  selected.value = id;
  target.value = id.slice(0, id.lastIndexOf("/"));
  adding.value = false;
}
const inTarget = computed(() => {
  const path = trail(target.value) ?? trail(String(roots.value[0].root));
  return { root: Number(path[0].id), folder: path.at(-1).id.split("/").slice(1).join("/"), label: path.map((p) => p.node.name).join("/") };
});
async function dropOn({ id, transfer }) {
  target.value = id;
  adding.value = true;
  await nextTick();
  uploader.value.take(transfer);
}
async function reload() {
  const { name } = props.project;
  try {
    const found = await getTree(name);
    if (name === props.project.name) roots.value = found.roots;
  } catch { /* keep the tree that is shown */ }
}
async function added(files) {
  await reload();
  const parent = `${files[0].root}/${files[0].path}`.split("/").slice(0, -1);
  parent.forEach((_, i) => open.value.add(parent.slice(0, i + 1).join("/")));
}
function show(id) {
  id.split("/").slice(0, -1).reduce((path, part) => {
    const next = path ? `${path}/${part}` : part;
    open.value.add(next);
    return next;
  }, "");
  pick(id);
  view.value = "tree";
}
function follow({ root, path }) {
  const id = `${root}/${path}`;
  const found = trail(id);
  if (!found) return play("error");
  play("go");
  if (!found.at(-1).node.children) show(id);
  else open.value.add(id);
}
</script>

<template>
  <div class="files">
    <div class="tools">
      <div role="group" aria-label="View"><RippleButton v-for="(label, key) in VIEWS" :key="key" :active="view === key" @click="view = key">{{ label }}</RippleButton></div>
      <div v-if="view === 'map'" role="group" aria-label="Arrange by">
        <RippleButton :active="measure === 'size'" @click="measure = 'size'">Storage</RippleButton>
        <RippleButton :active="measure === 'count'" @click="measure = 'count'">Number of files</RippleButton>
      </div>
      <RippleButton v-else-if="view === 'tree' && roots?.length" :active="adding" @click="adding = !adding">Upload</RippleButton>
    </div>

    <template v-if="view === 'changes'">
      <p v-if="!project.repos.length" class="empty">No git repository linked.</p>
      <div v-else class="changes">
        <p v-for="r in project.repos" :key="r.name" class="soft branch">
          {{ r.name }} is on <span class="num">{{ r.branch }}</span> with {{ r.uncommitted ? plural(r.uncommitted, "uncommitted file") : "nothing uncommitted" }}.
        </p>
        <div>
          <h3>Recent files</h3>
          <ul class="rows"><li v-for="f in project.files" :key="f.repo + f.path"><span class="num path">{{ f.path }}</span><span class="small" :class="f.ts ? 'soft' : 'changed'">{{ f.ts ? ago(f.ts) : "Uncommitted" }}</span></li></ul>
        </div>
        <div>
          <h3>Commits</h3>
          <ul class="rows"><li v-for="c in project.commits" :key="c.repo + c.sha"><span class="path">{{ c.subject }}</span><span class="soft small">{{ ago(c.ts) }}</span></li></ul>
        </div>
      </div>
    </template>
    <p v-else-if="problem" class="empty" role="alert">{{ problem }}</p>
    <p v-else-if="!roots" class="empty" role="status">Reading the folder.</p>
    <p v-else-if="!roots.length" class="empty">This project's folder was not found. Check its paths in the config file.</p>

    <div v-else-if="view === 'tree'" class="split">
      <ul class="tree" aria-label="Files">
        <FileTree v-for="r in roots" :key="r.root" :node="r" :id="String(r.root)" :open="open" :selected="adding ? target : selected" @toggle="toggle" @pick="pick" @drop="dropOn" />
      </ul>
      <FileUpload v-if="mounted" v-show="adding" ref="uploader" :key="project.name" :project="project.name" v-bind="inTarget" @added="added" />
      <FilePreview v-show="!adding" :project="project.name" :file="file" @follow="follow" />
    </div>

    <div v-else>
      <nav aria-label="Folder" class="crumbs">
        <template v-if="roots.length > 1"><button v-for="r in roots" :key="r.root" type="button" :class="{ here: crumbs[0].id === String(r.root) }" @click="play('press'); folder = String(r.root)">{{ r.name }}</button></template>
        <button v-else type="button" :disabled="crumbs.length === 1" @click="play('close'); folder = crumbs[0].id">{{ crumbs[0].node.name }}</button>
        <template v-for="(c, i) in crumbs.slice(1)" :key="c.id"><span aria-hidden="true">/</span><button type="button" :disabled="i === crumbs.length - 2" @click="play('close'); folder = c.id">{{ c.node.name }}</button></template>
      </nav>
      <FileMap :node="crumbs.at(-1).node" :id="crumbs.at(-1).id" :measure="measure" @enter="folder = $event" @pick="show" />
    </div>
  </div>
</template>

<style scoped>
.tools { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 24px; margin-bottom: 18px; font-size: 14px; }
.tools > div { display: flex; gap: 4px; }
.split { display: grid; grid-template-columns: minmax(200px, 290px) minmax(0, 1fr); gap: 24px; height: min(72vh, 720px); }
.tree { overflow: auto; padding: 2px 4px 20px 0; scrollbar-width: thin; }
.crumbs { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; font-size: 14px; color: var(--soft); margin-bottom: 4px; }
.crumbs button { padding: 3px 0; border-bottom: 1px solid var(--red); } .crumbs button:disabled, .crumbs .here { color: var(--ink); border-color: transparent; cursor: var(--arrow); }
.crumbs button:hover { color: var(--ink); }
.changes { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 24px 48px; }
.branch { grid-column: 1 / -1; }
h3 { font-size: 16px; margin-bottom: 4px; }
.rows li { display: flex; justify-content: space-between; align-items: baseline; gap: 22px; padding: 13px 0; border-bottom: 1px solid var(--line); }
.path { overflow-wrap: anywhere; min-width: 0; } .num.path { font-size: 13.5px; }
.small { font-size: 13.5px; flex: none; } .changed { color: var(--red); }
@media (max-width: 760px) { .split { grid-template-columns: minmax(0, 1fr); height: auto; } .tree { max-height: 300px; } }
</style>
