<script setup>
import * as d3 from "d3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { reducedMotion } from "../motion.js";
import { day } from "../store.js";

const props = defineProps({
  days: { type: Array, required: true }, // ISO dates, oldest first
  series: { type: Array, required: true }, // [{ name, values }]
  selected: { type: String, default: "" },
  format: { type: Function, default: String },
});

const svg = ref(null);
const active = ref(null);
const unit = ref(1);
const ROWS = 14;
const PITCH = 8;
const HEIGHT = ROWS * PITCH;
let observer;

const totals = computed(() => props.days.map((_, i) => d3.sum(props.series, (s) => s.values[i])));
const chosen = computed(() => props.series.find((s) => s.name === props.selected)?.values);
const label = computed(() => active.value === null ? null
  : day(props.days[active.value], { weekday: "short", month: "short", day: "numeric" }));

function draw() {
  const width = svg.value.clientWidth;
  if (!width) return;
  const step = width / props.days.length;
  const across = Math.max(1, Math.min(4, Math.floor((step - 5) / PITCH)));
  const most = d3.max(totals.value) || 1;
  // The smallest round unit whose tallest column still fits.
  let marks = ROWS * across;
  while (most / d3.tickStep(0, most, marks) > ROWS * across) marks *= 0.8;
  unit.value = d3.tickStep(0, most, marks);
  const count = (v) => (v > 0 ? Math.max(1, Math.round(v / unit.value)) : 0);
  const dots = props.days.flatMap((_, i) => {
    const mine = count(chosen.value?.[i] ?? 0);
    return d3.range(Math.max(mine, count(totals.value[i]))).map((k) => ({
      key: `${i}-${k}`, lit: k < mine,
      x: step * (i + 0.5) + ((k % across) - (across - 1) / 2) * PITCH,
      y: HEIGHT - PITCH / 2 - Math.floor(k / across) * PITCH,
    }));
  });
  const root = d3.select(svg.value).attr("viewBox", `0 0 ${width} ${HEIGHT + 26}`);
  root.select(".band").attr("opacity", active.value === null ? 0 : 1)
    .attr("x", step * (active.value ?? 0)).attr("width", step).attr("height", HEIGHT).attr("fill", "rgba(255,228,224,.07)");
  root.select(".dots").selectAll("circle").data(dots, (d) => d.key)
    .join((enter) => enter.append("circle").attr("r", 0).attr("fill", "#6d5552"), (update) => update, (exit) => exit.remove())
    .attr("cx", (d) => d.x).attr("cy", (d) => d.y)
    .transition().duration(reducedMotion() ? 0 : 280).attr("r", (d) => (d.lit ? 2.9 : 2.2)).attr("fill", (d) => (d.lit ? "#e5383f" : "#6d5552"));
  root.select(".base").attr("x2", width).attr("y1", HEIGHT + 2).attr("y2", HEIGHT + 2).attr("stroke", "rgba(255,228,224,.16)");
  const weeks = props.days.map((d, i) => ({ d, i }))
    .filter(({ d, i }) => new Date(`${d}T00:00:00`).getDay() === 1 && width - step * i > 44);
  root.select(".weeks").selectAll("text").data(weeks, (w) => w.d).join("text")
    .attr("x", (w) => step * w.i).attr("y", HEIGHT + 20).attr("fill", "#a39592").attr("font-size", 11).text((w) => day(w.d));
}

function point(e) {
  const box = svg.value.getBoundingClientRect();
  const i = Math.floor(((e.clientX - box.left) / box.width) * props.days.length);
  active.value = Math.max(0, Math.min(props.days.length - 1, i));
}
function key(e) {
  const move = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
  if (!move) return;
  e.preventDefault();
  active.value = Math.max(0, Math.min(props.days.length - 1, (active.value ?? props.days.length - 1) + move));
}

onMounted(() => {
  observer = new ResizeObserver(draw);
  observer.observe(svg.value);
});
onBeforeUnmount(() => observer.disconnect());
watch(() => [props.series, props.selected, active.value], draw);
</script>

<template>
  <div>
    <svg ref="svg" role="img" tabindex="0" aria-label="Daily totals. Use the left and right arrow keys to read each day."
      @pointermove="point" @pointerleave="active = null" @focus="active ??= days.length - 1" @blur="active = null" @keydown="key">
      <rect class="band" rx="4" /><line class="base" /><g class="dots" /><g class="weeks" />
    </svg>
    <p class="tip-line" aria-live="polite">
      <template v-if="label">
        <b>{{ label }}</b>: {{ format(totals[active]) }} in total<template v-if="chosen">, {{ format(chosen[active]) }} on {{ selected }}</template>
      </template>
      <template v-else>One dot is {{ format(unit) }}.</template>
    </p>
  </div>
</template>

<style scoped>
svg { display: block; width: 100%; height: 138px; touch-action: pan-y; }
.tip-line { margin-top: 10px; }
</style>
