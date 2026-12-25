<script setup>
// A picture on its way into a project: a dithered print that develops into the photo as it uploads.
// Idea: "upload progress" by aadi. Written for Overture.
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { bytes } from "../files.js";
import { animate, reducedMotion } from "../motion.js";
import { pick } from "../theme.js";

const props = defineProps({ row: { type: Object, required: true }, label: { type: String, required: true } });
const emit = defineEmits(["unreadable"]);
const SEGMENTS = 44;
const CELL = 3;
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((n) => (n + 0.5) / 16);

const canvas = ref(null);
const photo = ref(null);
const url = URL.createObjectURL(props.row.file);
const shown = ref(reducedMotion() ? 1 : 0); // never ahead of what has really been sent
const done = computed(() => props.row.state === "done" && shown.value === 1);
const left = computed(() => {
  const { file, sent, speed, pace } = props.row;
  const seconds = Math.max(speed ? (file.size - sent) / speed : 0, (1 - shown.value) * pace / 1000);
  return seconds < 1 ? "under 1 s left" : `${Math.ceil(seconds)} s left`;
});

let print = null; // { cols, rows, light }: the photo as a coarse grid of brightness
function develop() {
  const { clientWidth: w, clientHeight: h } = photo.value;
  if (!w || !h) return;
  const cols = Math.ceil(w / CELL);
  const rows = Math.ceil(h / CELL);
  const small = Object.assign(document.createElement("canvas"), { width: cols, height: rows }).getContext("2d", { willReadFrequently: true });
  small.fillStyle = "#fff"; // under transparent pictures
  small.fillRect(0, 0, cols, rows);
  small.drawImage(photo.value, 0, 0, cols, rows);
  const { data } = small.getImageData(0, 0, cols, rows);
  const light = Float32Array.from({ length: cols * rows }, (_, i) => (data[i * 4] * 0.3 + data[i * 4 + 1] * 0.59 + data[i * 4 + 2] * 0.11) / 255);
  canvas.value.width = cols * CELL;
  canvas.value.height = rows * CELL;
  print = { cols, rows, light };
}
const start = performance.now();
function draw() {
  const { row } = props;
  const sent = row.state === "done" ? 1 : Math.min(0.99, row.sent / Math.max(1, row.file.size));
  shown.value = Math.min(sent, row.pace ? (performance.now() - start) / row.pace : 1);
  if (!print || !canvas.value) return;
  const ctx = canvas.value.getContext("2d");
  ctx.clearRect(0, 0, canvas.value.width, canvas.value.height);
  if (shown.value === 1) return;
  const paper = pick("#f1e0dd", "#0c0607");
  const ink = pick("#4a1f1e", "#f0dcd8");
  const front = pick("#c4161f", "#ff3d45");
  const night = pick(false, true);
  for (let y = 0; y < print.rows; y += 1) {
    for (let x = 0; x < print.cols; x += 1) {
      const grain = BAYER[(y % 4) * 4 + (x % 4)];
      const ahead = 0.8 * (x / print.cols) + 0.2 * BAYER[((x * 7 + y * 3) % 4) * 4 + ((y * 5 + x) % 4)] - shown.value;
      if (ahead < 0) continue; // developed: the photo shows through
      ctx.fillStyle = paper;
      ctx.fillRect(x * CELL, y * CELL, CELL, CELL);
      const bright = print.light[y * print.cols + x];
      if (night ? bright > grain : bright < grain) {
        ctx.fillStyle = ahead < 0.05 ? front : ink;
        ctx.fillRect(x * CELL, y * CELL, CELL - 0.6, CELL - 0.6);
      }
    }
  }
}
let stop = () => {};
onMounted(() => { stop = animate(draw, 40); });
onBeforeUnmount(() => { stop(); URL.revokeObjectURL(url); });
</script>

<template>
  <div class="picture">
    <div class="stage"><div class="frame"><img ref="photo" :src="url" alt="" @load="develop" @error="emit('unreadable')"><canvas ref="canvas" aria-hidden="true" /></div></div>
    <div class="facts"><strong>{{ row.name }}</strong><span class="num" :class="{ done }">{{ done ? "Added" : `${Math.floor(shown * 100)}%` }}</span></div>
    <div class="bar" role="progressbar" :aria-label="`Uploading ${row.name}`" :aria-valuenow="Math.floor(shown * 100)" aria-valuemin="0" aria-valuemax="100"><i v-for="n in SEGMENTS" :key="n" :class="{ lit: n <= shown * SEGMENTS }" /></div>
    <div class="facts soft"><span>{{ done ? `${bytes(row.file.size)} in ${label}` : `${bytes(Math.round(shown * row.file.size))} of ${bytes(row.file.size)}` }}</span><span v-if="!done && row.speed">{{ bytes(Math.round(row.speed)) }}/s, {{ left }}</span></div>
  </div>
</template>

<style scoped>
.picture { display: flex; flex-direction: column; gap: 9px; }
.stage { flex: 1; min-height: 0; display: grid; place-items: center; overflow: hidden; border-radius: 20px; background: radial-gradient(circle, light-dark(rgba(101, 48, 46, .2), rgba(255, 228, 224, .13)) .9px, transparent 1.2px) 50% 50% / 13px 13px light-dark(#f1e0dd, #0c0607); }
.frame { position: relative; display: flex; }
img { max-width: min(574px, 100vw - 90px); max-height: 238px; min-height: 60px; object-fit: contain; }
canvas { position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated; }
.facts { display: flex; justify-content: space-between; gap: 16px; padding: 0 9px; line-height: 1.3; font-size: 13px; white-space: nowrap; } .facts:last-child { padding-bottom: 3px; }
strong { font-size: 14.5px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; } .num { transition: color .3s; } .done { color: var(--red); }
.bar { display: flex; gap: 3px; height: 13px; padding: 0 9px; }
.bar i { flex: 1; border-radius: 2px; background: light-dark(#dfc5c1, #2c1b1d); transition: background .2s; } .bar .lit { background: var(--red); }
</style>
