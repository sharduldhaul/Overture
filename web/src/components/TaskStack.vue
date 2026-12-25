<script setup>
// A pile of cards that fans out into a list on hover, focus or press.
import { computed, onBeforeUnmount, ref } from "vue";
import { play } from "../sound.js";

const props = defineProps({
  items: { type: Array, required: true }, // { title, note, meta, lit }
  label: { type: String, required: true },
  empty: { type: String, default: "Nothing here." },
});
const PEEK = 12;
const GAP = 8;
const CARD = 66;
const pinned = ref(false);
const near = ref(false);
const open = computed(() => props.items.length > 1 && (pinned.value || near.value));
const behind = computed(() => Math.min(props.items.length - 1, 2));
const height = computed(() => (open.value
  ? props.items.length * (CARD + GAP) - GAP : CARD + behind.value * PEEK));

let timer = 0;
function set(value) {
  // A short wait keeps piles closed while the pointer only passes over them.
  clearTimeout(timer);
  if (near.value === value) return;
  timer = setTimeout(() => {
    near.value = value;
    if (!pinned.value && props.items.length > 1) play(value ? "open" : "close");
  }, value ? 130 : 60);
}
onBeforeUnmount(() => clearTimeout(timer));
function place(i) {
  if (open.value) return { transform: `translateY(${i * (CARD + GAP)}px)`, zIndex: 100 - i, transitionDelay: `${Math.min(i, 8) * 18}ms` };
  const depth = Math.min(i, 2);
  return { transform: `translateY(${(behind.value - depth) * PEEK}px) scale(${1 - depth * 0.05})`, zIndex: 100 - i, opacity: i > 2 ? 0 : 1 };
}
function toggle() {
  pinned.value = !pinned.value;
  play(pinned.value ? "open" : "close");
}
</script>

<template>
  <p v-if="!items.length" class="soft">{{ empty }}</p>
  <div v-else class="stack" @pointerenter="(e) => e.pointerType === 'mouse' && set(true)" @pointerleave="set(false)">
    <button v-if="items.length > 1" type="button" class="count" :aria-expanded="pinned" @click="toggle">
      {{ label }} ({{ items.length }})<span>{{ pinned ? "Fold" : "Keep open" }}</span>
    </button>
    <ol :style="{ height: `${height}px` }" :aria-label="label">
      <li v-for="(item, i) in items" :key="i" :style="place(i)" :class="{ lit: item.lit, deep: i && !open }">
        <i aria-hidden="true" />
        <div><strong :title="item.title">{{ item.title }}</strong><small v-if="item.note">{{ item.note }}</small></div>
        <span v-if="item.meta" class="num">{{ item.meta }}</span>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.count { display: flex; justify-content: space-between; width: 100%; color: var(--soft); font-size: 13px; margin-bottom: 10px; }
.count span { opacity: 0; transition: opacity .2s; }
.stack:hover .count span, .count:focus-visible span, .count[aria-expanded=true] span { opacity: 1; }
ol { position: relative; isolation: isolate; transition: height .5s cubic-bezier(.2, .9, .3, 1); }
li {
  position: absolute; inset: 0 0 auto; height: 66px; display: flex; align-items: center; gap: 13px; padding: 0 17px;
  background: light-dark(#f6eae8, #171011); border: 1px solid var(--line); border-radius: 18px; transform-origin: top;
  transition: transform .6s var(--spring), opacity .25s;
}
li.deep > * { opacity: 0; } li > * { transition: opacity .2s; }
li i { width: 8px; height: 8px; border-radius: 50%; background: var(--faint); flex: none; }
li.lit i { background: var(--red); box-shadow: 0 0 12px var(--red); }
li div { min-width: 0; flex: 1; }
strong, small { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
strong { font-weight: 500; } small { color: var(--soft); font-size: 13px; }
li .num { color: var(--soft); font-size: 13px; }
</style>
