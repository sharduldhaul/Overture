<script setup>
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { bytes, getDiagram, getFile, isPicture } from "../files.js";
import { play } from "../sound.js";
import { ago } from "../store.js";

const props = defineProps({ project: { type: String, required: true }, file: { type: Object, default: null } });
const emit = defineEmits(["follow"]);
const found = ref(null);
const problem = ref("");
const html = ref("");
const source = ref(false);
const picture = ref("");
function clear() { if (picture.value) URL.revokeObjectURL(picture.value); picture.value = ""; }
onBeforeUnmount(clear);
const name = computed(() => props.file?.path.split("/").pop() ?? "");
const isMarkdown = computed(() => /\.(md|markdown)$/i.test(name.value));
const lines = computed(() => found.value?.text.replace(/\n$/, "").split("\n").length ?? 0);

async function paint() {
  const mine = found.value;
  const reader = await import("../reader.js");
  if (mine !== found.value || !mine) return;
  html.value = isMarkdown.value && !source.value ? reader.markdown(mine.text) : reader.code(mine.text, name.value);
}
watch(() => props.file, async (file) => {
  if (!file) return;
  problem.value = "";
  try {
    if (isPicture(file.path)) {
      const { image } = await getDiagram(props.project, file);
      if (file !== props.file) return;
      clear();
      found.value = null;
      picture.value = URL.createObjectURL(image);
      return;
    }
    const result = await getFile(props.project, file);
    if (file !== props.file) return;
    clear();
    found.value = result;
    source.value = false;
    await paint();
  } catch (error) {
    if (file !== props.file) return;
    clear();
    found.value = null;
    problem.value = error.message;
  }
}, { immediate: true });

function flip() {
  source.value = !source.value;
  html.value = "";
  play("press");
  paint();
}
/** Links to files in the project open here; web links open a new tab. */
function follow(event) {
  const link = event.target.closest("a");
  if (!link) return;
  event.preventDefault();
  const href = link.getAttribute("href") || "";
  if (/^(https?:|mailto:)/i.test(href)) return window.open(href, "_blank", "noopener,noreferrer");
  if (href.startsWith("#") || /^[a-z]+:/i.test(href)) return;
  const base = href.startsWith("/") ? [] : props.file.path.split("/").slice(0, -1);
  for (const part of decodeURIComponent(href.split(/[#?]/)[0]).split("/")) {
    if (part === "..") base.pop();
    else if (part && part !== ".") base.push(part);
  }
  emit("follow", { root: props.file.root, path: base.join("/") });
}
</script>

<template>
  <article class="preview">
    <p v-if="!file" class="empty">Choose a file to read it here.</p>
    <template v-else>
      <header>
        <div><h3>{{ name }}</h3><p v-if="found" class="soft num">{{ bytes(found.size) }}, {{ ago(found.modified) }}</p></div>
        <button v-if="isMarkdown && found" type="button" @click="flip">{{ source ? "Show page" : "Show source" }}</button>
      </header>
      <p v-if="problem" class="empty" role="alert">{{ problem }}</p>
      <div v-else-if="picture" class="picture"><img :src="picture" :alt="name"></div>
      <template v-else-if="found">
        <!-- Both kinds of HTML come from reader.js, which cleans or escapes the text. -->
        <div v-if="isMarkdown && !source" class="prose" @click="follow" v-html="html" />
        <div v-else class="code" tabindex="0" :aria-label="`Contents of ${name}`"><pre class="gutter" aria-hidden="true">{{ Array.from({ length: lines }, (_, i) => i + 1).join("\n") }}</pre><pre><code v-html="html" /></pre></div>
        <p v-if="found.cut" class="soft cut">The first {{ bytes(400000) }} are shown.</p>
      </template>
    </template>
  </article>
</template>

<style scoped>
.preview { min-width: 0; border: 1px solid var(--line); border-radius: 18px; background: light-dark(rgba(246, 234, 232, .78), rgba(5, 3, 4, .62)); overflow: hidden; display: flex; flex-direction: column; }
.preview > .empty { margin: auto; padding: 32px; text-align: center; }
header { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 13px 18px; border-bottom: 1px solid var(--line); }
header div { min-width: 0; } h3 { font-size: 15px; overflow-wrap: anywhere; } header p { font-size: 12px; }
header button { flex: none; color: var(--soft); font-size: 13.5px; padding: 5px 13px; border: 1px solid var(--line); border-radius: 99px; }
header button:hover { color: var(--ink); border-color: var(--red); }
.picture { flex: 1; min-height: 0; display: grid; place-items: center; padding: 22px; background: radial-gradient(light-dark(rgba(65, 16, 16, .112), rgba(255, 228, 224, .09)) 1px, transparent 1.2px) 0 0 / 14px 14px; }
.picture img { max-width: 100%; max-height: 100%; min-height: 0; object-fit: contain; border-radius: 6px; }
.code { display: flex; overflow: auto; flex: 1; }
pre { font: 13px/1.62 var(--mono); padding: 16px 18px; tab-size: 4; margin: 0; }
.gutter { position: sticky; left: 0; padding-right: 12px; text-align: right; color: light-dark(#a36965, #6f5f5d); background: light-dark(#f6eae8, #080506); user-select: none; }
.cut { padding: 10px 18px; border-top: 1px solid var(--line); font-size: 13px; }
.prose { overflow: auto; flex: 1; padding: 22px 26px 34px; overflow-wrap: break-word; }
.prose :deep(*) { max-width: 74ch; }
.prose :deep(h1) { font-size: 28px; margin: 4px 0 12px; } .prose :deep(h2) { font-size: 20px; margin: 28px 0 8px; }
.prose :deep(:is(h3, h4, h5, h6)) { font-size: 16px; font-weight: 500; margin: 22px 0 6px; }
.prose :deep(:is(p, ul, ol, blockquote, pre, table)) { margin: 0 0 13px; }
.prose :deep(:is(ul, ol)) { padding-left: 22px; } .prose :deep(ul) { list-style: disc; } .prose :deep(ol) { list-style: decimal; }
.prose :deep(li::marker) { color: var(--red); } .prose :deep(li:has(> input)) { list-style: none; margin-left: -20px; }
.prose :deep(a) { border-bottom: 1px solid var(--red); }
.prose :deep(code) { font: .88em var(--mono); background: light-dark(rgba(65, 16, 16, .1), rgba(255, 228, 224, .08)); padding: 2px 5px; border-radius: 5px; }
.prose :deep(pre) { background: light-dark(#f6eae8, #080506); border: 1px solid var(--line); border-radius: 12px; overflow: auto; max-width: 100%; padding: 13px 16px; font: 13px/1.62 var(--mono); }
.prose :deep(input) { accent-color: var(--blood); }
.prose :deep(pre code) { background: none; padding: 0; font-size: 13px; }
.prose :deep(blockquote) { border-left: 2px solid var(--blood); padding-left: 16px; color: var(--soft); }
.prose :deep(table) { display: block; overflow-x: auto; } .prose :deep(:is(th, td)) { text-align: left; }
.prose :deep(hr) { border: 0; border-top: 1px solid var(--line); margin: 24px 0; }
.preview :deep(:is(.hljs-keyword, .hljs-tag, .hljs-name, .hljs-selector-tag, .hljs-literal)) { color: light-dark(#b5121b, #ff6b6f); }
.preview :deep(:is(.hljs-string, .hljs-regexp, .hljs-addition)) { color: light-dark(#8a4b1c, #e8c3a4); }
.preview :deep(:is(.hljs-comment, .hljs-quote, .hljs-meta)) { color: light-dark(#845e5b, #92807d); }
.preview :deep(:is(.hljs-number, .hljs-symbol, .hljs-attr, .hljs-attribute)) { color: light-dark(#a83a4b, #f2a7a2); }
.preview :deep(:is(.hljs-title, .hljs-section, .hljs-built_in, .hljs-type)) { color: light-dark(#240707, #fff); }
@media (max-width: 640px) { .prose { padding: 18px 16px 28px; } }
</style>
