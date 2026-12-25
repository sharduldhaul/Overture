<script setup>
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import Drawing from "../charts/Drawing.vue";
import { EMPTY_SCENE, getDiagrams, isPicture, putDiagram } from "../files.js";
import { play } from "../sound.js";
import { ago } from "../store.js";
import FileUpload from "./FileUpload.vue";

const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const found = ref(null);
const problem = ref("");
const naming = ref(false);
const title = ref("");
const error = ref("");
const busy = ref(false);
const field = ref(null);
const adding = ref(false);
const mounted = ref(false); // once opened, it stays, so running uploads can finish
watch(adding, (on) => { if (on) mounted.value = true; });
const uploader = ref(null);
const belongs = (name) => /\.excalidraw$/i.test(name) || isPicture(name);
const slug = computed(() => title.value.trim().toLowerCase().replace(/\.excalidraw$/, "")
  .replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 80));
const page = (d) => ({ name: "diagram", params: { name: props.name }, query: { root: d.root, path: d.path } });

async function start() {
  naming.value = true;
  play("open");
  await nextTick();
  field.value?.focus();
}
async function create() {
  if (!slug.value || busy.value) return;
  busy.value = true;
  error.value = "";
  const file = { root: 0, path: `${found.value.folder}/${slug.value}.excalidraw` };
  try {
    await putDiagram(props.name, file, EMPTY_SCENE);
    play("done");
    router.push(page(file));
  } catch (e) {
    error.value = e.message;
    play("error");
  } finally {
    busy.value = false;
  }
}
function cancel() {
  naming.value = false;
  title.value = error.value = "";
}
async function load() {
  try {
    found.value = await getDiagrams(props.name);
  } catch (e) {
    problem.value = e.message;
  }
}
onMounted(load);
async function drop(event) {
  if (!found.value.can_create || !event.dataTransfer.types.includes("Files")) return;
  adding.value = true;
  await nextTick();
  uploader.value.take(event.dataTransfer);
}
// "Draw a diagram" in the plus menu lands here, ready for a name.
watch(() => [route.query.new, found.value], () => {
  if (!route.query.new || !found.value) return;
  router.replace({ query: { ...route.query, new: undefined } });
  start();
}, { immediate: true });
</script>

<template>
  <p v-if="problem" class="empty" role="alert">{{ problem }}</p>
  <p v-else-if="!found" class="empty" role="status">Looking for diagrams.</p>
  <div v-else @dragover.prevent @drop.prevent="drop">
  <FileUpload v-if="mounted" v-show="adding" ref="uploader" class="adding" :project="name" :root="0" :folder="found.folder" :label="found.folder" :only="belongs" hint="Only Excalidraw files and pictures go here." @added="load" />
  <ul>
    <li v-if="found.can_create" class="new">
      <form v-if="naming" @submit.prevent="create" @keydown.esc="cancel">
        <label for="diagram-name">Name</label>
        <input id="diagram-name" ref="field" v-model="title" autocomplete="off" maxlength="80" placeholder="Login flow">
        <p class="soft">{{ error || `Saves to ${found.folder}/${slug || "name"}.excalidraw` }}</p>
        <div><button type="submit" class="go" :disabled="!slug || busy">Start drawing</button><button type="button" @click="cancel">Cancel</button></div>
      </form>
      <template v-else><button type="button" class="add" @click="start">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
        New diagram
      </button><button type="button" class="or" :aria-expanded="adding" @click="adding = !adding; play(adding ? 'open' : 'close')">{{ adding ? "Close upload" : "Upload a file" }}</button></template>
    </li>
    <li v-for="d in found.diagrams" :key="`${d.root}/${d.path}`">
      <RouterLink :to="page(d)" @mouseenter="play('hover')" @click="play('go')">
        <Drawing :name="name" :file="d" />
        <span class="about"><strong>{{ d.name }}</strong>
          <span class="soft swap"><span>{{ ago(d.modified) }}</span><span :class="{ moved: !d.home }">{{ d.folder }}</span></span></span>
      </RouterLink>
    </li>
  </ul>
  </div>
</template>

<style scoped>
ul { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 20px; }
li { height: 260px; position: relative; }
.adding { margin-bottom: 20px; }
.or { position: absolute; left: 50%; bottom: 20px; translate: -50%; white-space: nowrap; font-size: 14px; color: var(--soft); border-bottom: 1px solid var(--blood); } .or:hover { color: var(--ink); border-color: var(--red); }
a, .add, form { display: flex; flex-direction: column; width: 100%; height: 100%; border: 1px solid var(--line); border-radius: 22px; overflow: hidden; background: light-dark(#f6eae8, #050203); transition: border-color .25s, translate .4s var(--spring), background .25s; }
a:hover, a:focus-visible, .add:hover, .add:focus-visible { border-color: light-dark(rgba(196, 22, 31, .51), rgba(229, 56, 63, .6)); translate: 0 -4px; }
a:focus-visible, .add:focus-visible { border-radius: 22px; }
.about { padding: 13px 18px 15px; border-top: 1px solid var(--line); min-width: 0; }
strong { display: block; font-weight: 500; font-size: 16px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.swap { display: grid; font-size: 13px; }
.swap span { grid-area: 1 / 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; direction: ltr; transition: opacity .2s, translate .3s; }
.swap span:last-child { opacity: 0; translate: 0 7px; } .moved { color: var(--red); }
a:is(:hover, :focus-visible) .swap span:first-child { opacity: 0; translate: 0 -7px; }
a:is(:hover, :focus-visible) .swap span:last-child { opacity: 1; translate: 0 0; }
.add { align-items: center; justify-content: center; gap: 12px; color: var(--soft); border-style: dashed; border-color: light-dark(rgba(65, 16, 16, .275), rgba(255, 228, 224, .22)); }
.add:hover { color: var(--ink); background: light-dark(#e6cfcc, #1b0608); } .add svg { color: var(--red); }
form { padding: 20px; gap: 9px; border-color: light-dark(rgba(196, 22, 31, .51), rgba(229, 56, 63, .6)); }
label { font-size: 13px; color: var(--soft); }
input { width: 100%; background: none; border: 0; border-bottom: 1px solid var(--red); padding: 4px 0 7px; font-size: 20px; letter-spacing: -.02em; outline-offset: 6px; }
input::placeholder { color: light-dark(#8a6461, #7d6d6b); }
form p { font-size: 13px; overflow-wrap: anywhere; }
form div { margin-top: auto; display: flex; gap: 8px; } form div button { padding: 8px 15px; border-radius: 99px; color: var(--soft); }
form div .go { background: var(--blood); color: var(--pale); } .go:disabled { opacity: .45; }
@media (hover: none) { .swap span:last-child.moved { opacity: 1; translate: 0 0; } .swap span:first-child:has(+ .moved) { opacity: 0; } }
</style>
