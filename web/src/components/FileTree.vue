<script setup>
// After Inspira UI's File Tree (MIT, see INSPIRA-UI-LICENSE).
import { ref } from "vue";
import { play } from "../sound.js";

defineProps({
  node: { type: Object, required: true },
  id: { type: String, required: true },
  open: { type: Set, required: true },
  selected: { type: String, default: "" },
});
const emit = defineEmits(["toggle", "pick", "drop"]);
const over = ref(false);
const holdsFiles = (event) => event.dataTransfer?.types.includes("Files");
const toggle = (id, open) => { play(open.has(id) ? "close" : "open"); emit("toggle", id); };
</script>

<template>
  <li v-if="node.children" :class="{ over }" @dragover.stop="(e) => { e.preventDefault(); over = !node.closed && holdsFiles(e); }" @dragleave.stop="over = false"
    @drop.stop="(e) => { e.preventDefault(); over = false; if (!node.closed && holdsFiles(e)) { emit('drop', { id, transfer: e.dataTransfer }); } }">
    <button type="button" :class="{ on: selected === id }" :aria-expanded="open.has(id)" :disabled="Boolean(node.closed)" :title="node.closed" @click="toggle(id, open)">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path v-if="open.has(id)" d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2" /><path v-else d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" /></svg>
      <span>{{ node.name }}</span>
    </button>
    <ul v-if="open.has(id)">
      <FileTree v-for="child in node.children" :key="child.name" :node="child" :id="`${id}/${child.name}`" :open="open" :selected="selected"
        @toggle="emit('toggle', $event)" @pick="emit('pick', $event)" @drop="emit('drop', $event)" />
      <li v-if="!node.children.length" class="none">Empty</li>
    </ul>
  </li>
  <li v-else>
    <button type="button" :class="{ on: selected === id }" :aria-current="selected === id || undefined" @click="play('press'); emit('pick', id)">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z" /><path d="M14 2v4a2 2 0 0 0 2 2h4" /></svg>
      <span>{{ node.name }}</span>
    </button>
  </li>
</template>

<style scoped>
button { display: flex; align-items: center; gap: 7px; max-width: 100%; padding: 4px 9px 4px 5px; border-radius: 8px; font-size: 14px; color: var(--soft); text-align: left; transition: color .15s, background .15s; }
button span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
button:hover:not(:disabled), button[aria-expanded=true] { color: var(--ink); }
button:disabled { opacity: .5; cursor: var(--arrow); }
.on { color: var(--ink); background: light-dark(rgba(181, 18, 27, .16), rgba(138, 10, 18, .5)); }
svg { width: 16px; height: 16px; flex: none; fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
[aria-expanded=true] > svg { stroke: var(--red); }
.over > button { color: var(--ink); background: light-dark(rgba(181, 18, 27, .16), rgba(138, 10, 18, .5)); box-shadow: 0 0 0 1px var(--red); }
ul { position: relative; margin-left: 12px; padding-left: 9px; animation: unfold .28s ease-out; }
ul::before { content: ""; position: absolute; left: 0; top: 4px; bottom: 4px; width: 1px; background: var(--line); transition: background .3s; }
ul:hover::before { background: light-dark(rgba(196, 22, 31, .383), rgba(229, 56, 63, .45)); }
.none { font-size: 13px; color: var(--soft); opacity: .7; padding: 4px 8px; }
@keyframes unfold { from { opacity: 0; transform: translateY(-5px); } }
</style>
