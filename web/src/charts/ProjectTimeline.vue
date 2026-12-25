<script setup>
import * as d3 from "d3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { reducedMotion } from "../motion.js";
import { AGENTS, day, hours, plural } from "../store.js";

const props = defineProps({
  project: { type: Object, required: true },
  days: { type: Array, required: true },
});

const svg = ref(null);
const active = ref(null);
const unit = ref(0.5);
const LEFT = 62;
const ROW = 34;
const COLUMN = 84;
const PITCH = 7;
let observer;

const rows = computed(() => Object.keys(AGENTS).filter((id) => props.project.agents[id])
  .map((id) => ({ id, name: AGENTS[id], values: props.project.agents[id].activity })));
const top = computed(() => rows.value.length * ROW + 10);
const height = computed(() => top.value + COLUMN + 26);
const worked = computed(() => props.days.map((d, i) => ({ d, i }))
  .filter(({ i }) => props.project.hours[i] > 0 || rows.value.some((r) => r.values[i])).reverse());
const caption = computed(() => {
  if (active.value === null) return null;
  const i = active.value;
  const parts = rows.value.filter((r) => r.values[i]).map((r) => `${r.name} ${plural(r.values[i], "step")}`);
  if (props.project.hours[i] > 0) parts.push(`${hours(props.project.hours[i])} tracked`);
  return { day: day(props.days[i], { weekday: "short", month: "short", day: "numeric" }), text: parts.join(", ") || "nothing recorded" };
});

function draw() {
  const width = svg.value.clientWidth;
  if (!width) return;
  const step = (width - LEFT) / props.days.length;
  const x = (i) => LEFT + step * (i + 0.5);
  const base = top.value + COLUMN;
  const root = d3.select(svg.value).attr("viewBox", `0 0 ${width} ${height.value}`);
  root.select(".band").attr("opacity", active.value === null ? 0 : 1).attr("fill", "rgba(255,228,224,.07)")
    .attr("x", LEFT + step * (active.value ?? 0)).attr("width", step).attr("height", base);

  const lines = [...rows.value.map((r, i) => ({ key: r.id, name: r.name, y: i * ROW + ROW / 2 })), { key: "hours", name: "Hours", y: base + 1 }];
  root.select(".lines").selectAll("line").data(lines, (d) => d.key).join("line")
    .attr("x1", LEFT).attr("x2", width).attr("y1", (d) => d.y).attr("y2", (d) => d.y).attr("stroke", "rgba(255,228,224,.12)");
  root.select(".names").selectAll("text").data(lines, (d) => d.key).join("text")
    .attr("y", (d) => (d.key === "hours" ? d.y - 2 : d.y + 4)).attr("fill", "#a39592").attr("font-size", 12).text((d) => d.name);

  const size = d3.scaleSqrt([0, d3.max(rows.value, (r) => d3.max(r.values)) || 1], [2, Math.min(12, Math.max(4.5, step * 0.46))]);
  const marks = rows.value.flatMap((r, row) => r.values.map((v, i) => ({ key: `${r.id}-${i}`, v, i, row })).filter((d) => d.v));
  root.select(".steps").selectAll("circle").data(marks, (d) => d.key)
    .join((enter) => enter.append("circle").attr("r", 0).attr("fill", "#e5383f"))
    .attr("cx", (d) => x(d.i)).attr("cy", (d) => d.row * ROW + ROW / 2)
    .transition().duration(reducedMotion() ? 0 : 420).delay((d) => (reducedMotion() ? 0 : d.i * 9)).ease(d3.easeBackOut).attr("r", (d) => size(d.v));

  const most = d3.max(props.project.hours) || 0;
  unit.value = [0.5, 1, 2].find((u) => most / u <= COLUMN / PITCH) ?? 4;
  const stack = props.project.hours.flatMap((h, i) =>
    d3.range(h > 0 ? Math.max(1, Math.round(h / unit.value)) : 0).map((k) => ({ key: `${i}-${k}`, i, k })));
  root.select(".hours").selectAll("circle").data(stack, (d) => d.key).join("circle")
    .attr("cx", (d) => x(d.i)).attr("cy", (d) => base - 5 - d.k * PITCH).attr("r", 2.3).attr("fill", "#d9cbc8");

  const weeks = props.days.map((d, i) => ({ d, i }))
    .filter(({ d, i }) => new Date(`${d}T00:00:00`).getDay() === 1 && width - x(i) > 44);
  root.select(".weeks").selectAll("text").data(weeks, (w) => w.d).join("text")
    .attr("x", (w) => x(w.i) - step / 2).attr("y", base + 20).attr("fill", "#a39592").attr("font-size", 11).text((w) => day(w.d));
}

function point(e) {
  const box = svg.value.getBoundingClientRect();
  const i = Math.floor(((e.clientX - box.left - LEFT) / (box.width - LEFT)) * props.days.length);
  active.value = i < 0 ? null : Math.min(props.days.length - 1, i);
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
watch(() => [props.project, active.value], draw, { flush: "post" });
</script>

<template>
  <div>
    <svg ref="svg" :style="{ height: `${height}px` }" role="img" tabindex="0"
      :aria-label="`Daily activity on ${project.name}, last 28 days. Use the left and right arrow keys to read each day.`"
      @pointermove="point" @pointerleave="active = null" @focus="active ??= days.length - 1" @blur="active = null" @keydown="key">
      <rect class="band" rx="4" /><g class="lines" /><g class="names" /><g class="steps" /><g class="hours" /><g class="weeks" />
    </svg>
    <p class="tip-line" aria-live="polite">
      <template v-if="caption"><b>{{ caption.day }}</b>: {{ caption.text }}</template>
      <template v-else>Larger dots mean more agent steps. One dot in Hours is {{ hours(unit) }}.</template>
    </p>
    <details v-if="worked.length">
      <summary>Daily figures</summary>
      <div class="scroll">
        <table>
          <thead><tr><th scope="col">Day</th><th v-for="r in rows" :key="r.id" scope="col">{{ r.name }}</th><th scope="col">Hours</th></tr></thead>
          <tbody class="num">
            <tr v-for="w in worked" :key="w.d">
              <td>{{ day(w.d) }}</td><td v-for="r in rows" :key="r.id">{{ r.values[w.i] }}</td><td>{{ project.hours[w.i].toFixed(1) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
  </div>
</template>

<style scoped>
svg { display: block; width: 100%; touch-action: pan-y; }
.tip-line { margin: 10px 0 14px; }
.scroll { overflow-x: auto; }
</style>
