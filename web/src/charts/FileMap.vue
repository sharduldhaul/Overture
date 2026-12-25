<script setup>
// A treemap of one folder: its children, and what is inside each of them.
import * as d3 from "d3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { bytes } from "../files.js";
import { reducedMotion } from "../motion.js";
import { play } from "../sound.js";
import { plural } from "../store.js";

const props = defineProps({
  node: { type: Object, required: true },
  id: { type: String, required: true },
  measure: { type: String, required: true }, // size or count
});
const emit = defineEmits(["enter", "pick"]);
const svg = ref(null);
const lit = ref(null);
let width = 0;
let observer;

const amount = (n) => (props.measure === "size" ? n.size : n.count ?? 1);
const share = (n) => amount(n) / (amount(props.node) || 1);
const percent = (n) => (share(n) < 0.001 ? "<0.1%" : `${(share(n) * 100).toFixed(1)}%`);
const facts = (n) => [bytes(n.size), n.children && plural(n.count, "file"), percent(n)].filter(Boolean).join(", ");
const shown = computed(() => lit.value ?? { name: props.node.name, node: props.node });

function draw() {
  if (!width) return;
  const height = width < 560 ? 460 : 540;
  const root = d3.hierarchy({ id: props.id, node: props.node, depth: 0 }, (d) => (d.depth < 2 && d.node.children?.length
    ? d.node.children.map((n) => ({ id: `${d.id}/${n.name}`, node: n, depth: d.depth + 1 })) : null))
    .sum((d) => (d.depth === 2 || !d.node.children?.length ? amount(d.node) : 0)).sort((a, b) => b.value - a.value);
  d3.treemap().size([width, height]).round(true).paddingOuter(3).paddingInner(3)
    .paddingTop((d) => (d.depth === 1 && d.children ? 25 : 3))(root);
  // Tiles too small to see are left out; the caption still counts them in their folder.
  const tiles = root.descendants().slice(1).filter((d) => d.x1 - d.x0 > 3 && d.y1 - d.y0 > 3);
  const strongest = d3.max(tiles.filter((d) => !d.children), (d) => d.value) || 1;
  const quick = reducedMotion() ? 0 : 520;
  const chart = d3.select(svg.value).attr("viewBox", `0 0 ${width} ${height}`).attr("height", height);

  const groups = chart.select(".tiles").selectAll("g.tile").data(tiles, (d) => d.data.id).join((enter) => {
    const g = enter.append("g").attr("class", "tile").attr("opacity", 0).attr("transform", (d) => `translate(${d.x0},${d.y0})`);
    g.append("rect").attr("class", "base").attr("rx", 7);
    g.append("rect").attr("class", "dots").attr("rx", 7);
    g.append("text").attr("x", 10).attr("y", 17);
    return g;
  }, (update) => update, (exit) => exit.remove()).order();

  const can = (d) => !d.data.node.closed;
  const big = (d) => d.x1 - d.x0 > 26 && d.y1 - d.y0 > 18;
  groups.classed("folder", (d) => Boolean(d.data.node.children)).classed("closed", (d) => Boolean(d.data.node.closed))
    .attr("role", (d) => (can(d) ? "button" : "img")).attr("tabindex", (d) => (can(d) && big(d) ? 0 : null))
    .attr("aria-label", (d) => `${d.data.node.name}, ${facts(d.data.node)}${d.data.node.closed ? `. ${d.data.node.closed}` : ""}`)
    .on("pointerenter focus", (_, d) => { lit.value = { name: d.data.id.slice(props.id.length + 1), node: d.data.node }; })
    .on("pointerleave blur", () => { lit.value = null; })
    .on("click", (event, d) => { event.stopPropagation(); choose(d); })
    .on("keydown", (event, d) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); choose(d); } });
  groups.transition().duration(quick).ease(d3.easeCubicOut).attr("opacity", 1).attr("transform", (d) => `translate(${d.x0},${d.y0})`);
  const sized = (s) => s.transition().duration(quick).ease(d3.easeCubicOut).attr("width", (d) => d.x1 - d.x0).attr("height", (d) => d.y1 - d.y0);
  sized(groups.select(".base"));
  sized(groups.select(".dots")).attr("opacity", (d) => (d.children ? 0 : 0.1 + 0.7 * Math.sqrt(d.value / strongest)));
  groups.select("text").text((d) => {
    const room = Math.floor((d.x1 - d.x0 - 18) / 7.1);
    const name = d.data.node.name;
    if (room < 3 || d.y1 - d.y0 < 22) return "";
    return name.length > room ? `${name.slice(0, room - 1)}…` : name;
  });
}
function choose(d) {
  if (d.data.node.closed) return;
  lit.value = null;
  if (d.data.node.children) { play("open"); emit("enter", d.data.id); } else { play("press"); emit("pick", d.data.id); }
}

onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    const next = Math.round(entry.contentRect.width);
    if (next && next !== width) { width = next; draw(); }
  });
  observer.observe(svg.value.parentElement);
});
onBeforeUnmount(() => observer.disconnect());
watch(() => [props.node, props.id, props.measure], () => { lit.value = null; draw(); }, { flush: "post" });
</script>

<template>
  <div class="map">
    <p class="tip-line"><b v-if="lit">{{ shown.name }}</b><span class="num">{{ facts(shown.node) }}</span><span v-if="shown.node.closed"> {{ shown.node.closed }}</span></p>
    <svg ref="svg" width="100%" role="group" :aria-label="`Treemap of ${node.name}`">
      <defs><pattern id="file-dots" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="3.5" cy="3.5" r="1.25" fill="var(--red)" /></pattern></defs>
      <g class="tiles" />
    </svg>
    <p v-if="!amount(node)" class="empty">This folder is empty.</p>
  </div>
</template>

<style scoped>
.map { min-width: 0; }
.tip-line { margin-bottom: 10px; overflow-wrap: anywhere; } .num { font-size: 13px; }
b + .num { margin-left: 10px; }
svg { display: block; overflow: visible; }
svg :deep(.base) { fill: light-dark(#f6eae8, #0a0506); stroke: light-dark(rgba(65, 16, 16, .15), rgba(255, 228, 224, .12)); transition: stroke .2s, fill .2s; }
svg :deep(.folder > .base) { fill: light-dark(rgba(218, 195, 192, .7), rgba(42, 12, 14, .55)); }
svg :deep(.dots) { fill: url(#file-dots); pointer-events: none; }
svg :deep(.closed .dots) { filter: grayscale(1) brightness(.75); }
svg :deep(text) { font: 12px var(--mono); fill: var(--ink); pointer-events: none; paint-order: stroke; stroke: light-dark(#f6eae8, #0a0506); stroke-width: 5px; stroke-linejoin: round; }
svg :deep(.tile[role=button]:is(:hover, :focus-visible) > .base) { stroke: var(--red); fill: light-dark(#d9c2bf, #2c090c); }
svg :deep(.tile) { outline: none; }
</style>
