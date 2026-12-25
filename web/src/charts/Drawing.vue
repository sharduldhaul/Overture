<script setup>
// A small picture of a diagram. The editor in pages/Diagram.vue shows it in full.
import * as d3 from "d3";
import { onBeforeUnmount, onMounted, ref } from "vue";
import { getDiagram } from "../files.js";

const props = defineProps({ name: { type: String, required: true }, file: { type: Object, required: true } });
const svg = ref(null);
const image = ref("");
const note = ref("");

const STROKE = "light-dark(#7e5956, #b9a8a5)";
const FILL = "light-dark(#dbc4c1, #2b1213)";

/** Outer edges of an element, before rotation. */
function edges(e) {
  if (!e.points) return [e.x, e.y, e.x + e.width, e.y + e.height];
  const [xs, ys] = [0, 1].map((k) => d3.extent(e.points, (p) => p[k]));
  return [e.x + xs[0], e.y + ys[0], e.x + xs[1], e.y + ys[1]];
}

function drawElement(e) {
  const g = d3.select(this);
  const [x0, y0, x1, y1] = edges(e);
  if (e.angle) g.attr("transform", `rotate(${(e.angle * 180) / Math.PI} ${(x0 + x1) / 2} ${(y0 + y1) / 2})`);
  const filled = e.backgroundColor && e.backgroundColor !== "transparent";
  const paint = (shape) => shape.attr("fill", filled ? FILL : "none").attr("stroke", STROKE)
    .attr("stroke-width", e.strokeWidth || 1.5)
    .attr("stroke-dasharray", { dashed: "8 6", dotted: "2 6" }[e.strokeStyle] ?? null);

  if (e.type === "rectangle") {
    paint(g.append("rect")).attr("x", e.x).attr("y", e.y).attr("width", e.width).attr("height", e.height)
      .attr("rx", e.roundness ? Math.min(24, Math.min(e.width, e.height) / 4) : 0);
  } else if (e.type === "ellipse") {
    paint(g.append("ellipse")).attr("cx", e.x + e.width / 2).attr("cy", e.y + e.height / 2)
      .attr("rx", e.width / 2).attr("ry", e.height / 2);
  } else if (e.type === "diamond") {
    const [cx, cy] = [e.x + e.width / 2, e.y + e.height / 2];
    paint(g.append("polygon")).attr("stroke-linejoin", "round").attr("points", [[cx, e.y], [x1, cy], [cx, y1], [e.x, cy]].join(" "));
  } else if (e.type === "text") {
    const line = (e.lineHeight || 1.25) * e.fontSize;
    const [anchor, x] = { center: ["middle", e.x + e.width / 2], right: ["end", x1] }[e.textAlign] ?? ["start", e.x];
    g.append("text").attr("fill", "var(--ink)").attr("font-size", e.fontSize).attr("text-anchor", anchor)
      .selectAll("tspan").data((e.text || "").split("\n")).join("tspan")
      .attr("x", x).attr("y", (_, i) => e.y + e.fontSize * 0.95 + i * line).text((t) => t);
  } else if (e.points?.length > 1) {
    const points = e.points.map(([x, y]) => [e.x + x, e.y + y]);
    paint(g.append("path")).attr("fill", "none").attr("stroke-linecap", "round")
      .attr("d", d3.line().curve(e.roundness ? d3.curveCatmullRom : d3.curveLinear)(points));
    const head = ([bx, by], [ax, ay]) => {
      const a = Math.atan2(ay - by, ax - bx);
      const wing = (turn) => [ax - 13 * Math.cos(a + turn), ay - 13 * Math.sin(a + turn)];
      paint(g.append("polyline")).attr("fill", "none").attr("stroke-linecap", "round").attr("stroke-dasharray", null)
        .attr("points", [wing(0.45), [ax, ay], wing(-0.45)].join(" "));
    };
    if (e.endArrowhead) head(points.at(-2), points.at(-1));
    if (e.startArrowhead) head(points[1], points[0]);
  }
}

function draw(elements) {
  const shown = elements.filter((e) => !e.isDeleted && ["rectangle", "ellipse", "diamond", "text", "arrow", "line"].includes(e.type));
  if (!shown.length) return false;
  const boxes = shown.map(edges);
  const [x0, y0, x1, y1] = [d3.min(boxes, (b) => b[0]), d3.min(boxes, (b) => b[1]), d3.max(boxes, (b) => b[2]), d3.max(boxes, (b) => b[3])];
  d3.select(svg.value).attr("viewBox", [x0 - 30, y0 - 30, x1 - x0 + 60, y1 - y0 + 60].join(" "))
    .selectAll("g").data(shown).join("g").each(drawElement);
  return true;
}

let gone = false;
onMounted(async () => {
  try {
    const found = await getDiagram(props.name, props.file);
    if (gone) return;
    if (found.image) image.value = URL.createObjectURL(found.image);
    else if (!draw(found.scene.elements)) note.value = "Blank";
  } catch {
    note.value = "No preview";
  }
});
onBeforeUnmount(() => {
  gone = true;
  if (image.value) URL.revokeObjectURL(image.value);
});
</script>

<template>
  <span class="drawing">
    <img v-if="image" :src="image" alt="">
    <span v-else-if="note" class="soft">{{ note }}</span>
    <svg v-else ref="svg" aria-hidden="true" />
  </span>
</template>

<style scoped>
.drawing { flex: 1; min-height: 0; display: grid; place-items: center; padding: 12px; background: radial-gradient(light-dark(rgba(65, 16, 16, .112), rgba(255, 228, 224, .09)) 1px, transparent 1.2px) 0 0 / 14px 14px; }
svg, img { width: 100%; height: 100%; min-height: 0; object-fit: contain; display: block; }
svg :deep(text) { font-family: "Geist Variable", sans-serif; }
</style>
