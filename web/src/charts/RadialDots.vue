<script setup>
import * as d3 from "d3";
import { computed, onMounted, ref, watch } from "vue";
import { reducedMotion } from "../motion.js";

const props = defineProps({
  items: { type: Array, required: true }, // [{ name, value }]
  selected: { type: String, default: "" },
  format: { type: Function, default: String },
});
const emit = defineEmits(["select"]);

const svg = ref(null);
const INNER = 84;
const OUTER = 166;
const PITCH = 8;
const TOP = 6;
const total = computed(() => d3.sum(props.items, (d) => d.value));
const current = computed(() => props.items.find((d) => d.name === props.selected));
const share = computed(() => (total.value && current.value ? (current.value.value / total.value) * 100 : 0));

/** The six largest items, plus one segment that holds the rest. */
function segments() {
  const sorted = props.items.filter((d) => d.value > 0).sort((a, b) => b.value - a.value);
  const parts = sorted.slice(0, TOP).map((d) => ({ key: d.name, value: d.value, names: [d.name] }));
  const rest = sorted.slice(TOP);
  if (rest.length) parts.push({ key: "\0other", value: d3.sum(rest, (d) => d.value), names: rest.map((d) => d.name) });
  let from = 0;
  for (const part of parts) {
    part.from = from;
    part.to = from += part.value / total.value;
  }
  if (parts.length) parts.at(-1).to = 1;
  return parts;
}

function draw() {
  const root = d3.select(svg.value);
  const parts = segments();
  const rings = d3.range(INNER, OUTER + 1, PITCH);
  const depth = d3.scaleSqrt([0, d3.max(parts, (d) => d.value) || 1], [2, rings.length]);
  const dots = rings.flatMap((r, ring) => {
    const count = Math.round((2 * Math.PI * r) / PITCH);
    return d3.range(count).map((k) => {
      const at = (k + 0.5) / count;
      const part = parts.find((p) => at < p.to);
      const gap = part && (part.to - part.from) * 2 * Math.PI * r > 20 && parts.length > 1
        && Math.min(at - part.from, part.to - at) * 2 * Math.PI * r < 4.6;
      const inside = part && !gap && ring < Math.round(depth(part.value));
      const angle = at * 2 * Math.PI;
      return {
        key: `${ring}-${k}`, x: Math.sin(angle) * r, y: -Math.cos(angle) * r,
        level: !inside ? 0 : part.names.includes(props.selected) ? 2 : 1,
      };
    });
  });
  const radius = [0.8, 2.1, 2.9];
  const fill = ["var(--faint)", "var(--dot)", "var(--red)"];
  root.select(".dots").selectAll("circle").data(dots, (d) => d.key)
    .join((enter) => enter.append("circle").attr("cx", (d) => d.x).attr("cy", (d) => d.y).attr("r", 0).attr("fill", fill[0]))
    .transition().duration(reducedMotion() ? 0 : 320).ease(d3.easeCubicOut)
    .attr("r", (d) => radius[d.level]).attr("fill", (d) => fill[d.level]);

  const lit = parts.find((p) => p.names.includes(props.selected));
  const angles = lit ? { a: lit.from * 2 * Math.PI, b: lit.to * 2 * Math.PI } : { a: 0, b: 0 };
  const line = d3.arc().innerRadius(OUTER + 9).outerRadius(OUTER + 10.5);
  root.select(".outline").attr("opacity", lit ? 1 : 0).transition().duration(reducedMotion() ? 0 : 420).ease(d3.easeCubicOut)
    .attrTween("d", function () {
      const move = d3.interpolate(this.angles || angles, angles);
      return (t) => {
        this.angles = move(t);
        return line({ startAngle: this.angles.a, endAngle: this.angles.b });
      };
    });

  const hit = d3.arc().innerRadius(INNER - 8).outerRadius(OUTER + 14);
  root.select(".hits").selectAll("path").data(parts, (d) => d.key).join("path")
    .attr("fill", "transparent").style("cursor", "var(--hand)")
    .attr("d", (d) => hit({ startAngle: d.from * 2 * Math.PI, endAngle: d.to * 2 * Math.PI }))
    .on("pointerenter click", (_, d) => { if (!d.names.includes(props.selected)) emit("select", d.names[0]); });
}

onMounted(() => {
  const ticks = [["00", 0, -1], ["25", 1, 0], ["50", 0, 1], ["75", -1, 0]];
  const marks = d3.select(svg.value).select(".ticks").selectAll("g").data(ticks).join("g");
  marks.append("line").attr("stroke", "var(--soft)")
    .attr("x1", (d) => d[1] * (OUTER + 14)).attr("x2", (d) => d[1] * (OUTER + 20))
    .attr("y1", (d) => d[2] * (OUTER + 14)).attr("y2", (d) => d[2] * (OUTER + 20));
  marks.append("text").text((d) => d[0]).attr("text-anchor", "middle").attr("dominant-baseline", "central")
    .attr("fill", "var(--soft)").attr("font-size", 11)
    .attr("x", (d) => d[1] * (OUTER + 31)).attr("y", (d) => d[2] * (OUTER + 31));
  draw();
});
watch(() => [props.items, props.selected], draw);
</script>

<template>
  <div class="ring">
    <svg ref="svg" viewBox="-208 -208 416 416" role="img"
      :aria-label="current ? `${current.name}: ${share.toFixed(1)} percent, ${format(current.value)}` : 'Share by project'">
      <g class="dots" /><path class="outline" fill="var(--red)" /><g class="ticks" /><g class="hits" />
    </svg>
    <div v-if="current" class="centre" aria-hidden="true">
      <span class="name">{{ current.name }}</span>
      <strong>{{ share.toFixed(1) }}<small>%</small></strong>
      <span class="num soft">{{ format(current.value) }}</span>
    </div>
  </div>
</template>

<style scoped>
.ring { position: relative; width: 100%; max-width: 440px; margin: 0 auto; container-type: inline-size; }
svg { display: block; width: 100%; }
.centre { position: absolute; inset: 0; margin: auto; width: 34cqw; height: fit-content; text-align: center; pointer-events: none; line-height: 1.2; }
.name { display: block; font-size: 13px; color: var(--soft); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
strong { display: block; font-size: clamp(28px, 10cqw, 42px); font-weight: 500; letter-spacing: -.05em; line-height: 1.15; }
small { font-size: .55em; color: var(--soft); }
.num { font-size: 13px; }
</style>
