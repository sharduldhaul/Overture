<script setup>
import * as d3 from "d3";
import { nextTick, onBeforeUnmount, ref, watch } from "vue";
import { reducedMotion } from "../motion.js";
import { play } from "../sound.js";

const props = defineProps({ name: { type: String, required: true } });

const svg = ref(null);
const kind = ref("loading"); // loading, drawing, image or failed
const image = ref("");
let request;
let zoom;

const STROKE = "#b9a8a5";
const FILL = "#2b1213";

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
    g.append("text").attr("fill", "#f4ecea").attr("font-size", e.fontSize).attr("text-anchor", anchor)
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
  if (!shown.length) throw new Error("empty drawing");
  const boxes = shown.map(edges);
  const [x0, y0, x1, y1] = [d3.min(boxes, (b) => b[0]), d3.min(boxes, (b) => b[1]), d3.max(boxes, (b) => b[2]), d3.max(boxes, (b) => b[3])];
  const root = d3.select(svg.value).attr("viewBox", [x0 - 30, y0 - 30, x1 - x0 + 60, y1 - y0 + 60].join(" "));
  const layer = root.select("g");
  layer.selectAll("g").data(shown).join("g").each(drawElement);
  // Plain scrolling and one-finger swipes keep moving the page.
  zoom = d3.zoom().scaleExtent([1, 10]).extent([[x0, y0], [x1, y1]]).translateExtent([[x0 - 30, y0 - 30], [x1 + 30, y1 + 30]])
    .filter((e) => (e.type === "wheel" ? e.ctrlKey || e.metaKey : e.touches ? e.touches.length > 1 : !e.button))
    .on("zoom", (e) => layer.attr("transform", e.transform));
  root.call(zoom).on("dblclick.zoom", null);
}

function change(factor) {
  play("press");
  const root = d3.select(svg.value).transition().duration(reducedMotion() ? 0 : 260);
  if (factor) root.call(zoom.scaleBy, factor);
  else root.call(zoom.transform, d3.zoomIdentity);
}

function clear() {
  request?.abort();
  if (image.value) URL.revokeObjectURL(image.value);
  image.value = "";
}

watch(() => props.name, async (name) => {
  clear();
  kind.value = "loading";
  const mine = (request = new AbortController());
  try {
    const response = await fetch(`/api/hld?project=${encodeURIComponent(name)}`, { signal: mine.signal });
    if (!response.ok) throw new Error(String(response.status));
    if (response.headers.get("Content-Type").startsWith("image/")) {
      image.value = URL.createObjectURL(await response.blob());
      kind.value = "image";
    } else {
      const file = await response.json();
      if (mine.signal.aborted) return;
      kind.value = "drawing";
      await nextTick();
      draw(file.elements);
    }
  } catch {
    if (!mine.signal.aborted) kind.value = "failed";
  }
}, { immediate: true });
onBeforeUnmount(clear);
</script>

<template>
  <p v-if="kind === 'loading'" class="empty" role="status">Loading the drawing.</p>
  <p v-else-if="kind === 'failed'" class="empty" role="alert">The drawing could not be loaded. Reload the page to try again, or check that the file opens in Excalidraw.</p>
  <img v-else-if="kind === 'image'" :src="image" :alt="`Design drawing for ${name}`">
  <figure v-else>
    <svg ref="svg" role="img" :aria-label="`Design drawing for ${name}`"><g /></svg>
    <figcaption>
      <span class="soft">Drag to move. Pinch, or hold ⌘ or Ctrl and scroll, to zoom.</span>
      <button type="button" aria-label="Zoom out" @click="change(1 / 1.6)">−</button>
      <button type="button" aria-label="Zoom in" @click="change(1.6)">+</button>
      <button type="button" @click="change(0)">Reset</button>
    </figcaption>
  </figure>
</template>

<style scoped>
figure { border: 1px solid var(--line); border-radius: 18px; overflow: hidden; background: rgba(5, 3, 4, .5); }
svg { display: block; width: 100%; height: min(62vh, 560px); cursor: grab; touch-action: pan-x pan-y; }
svg:active { cursor: grabbing; }
svg :deep(text) { font-family: "Geist Variable", sans-serif; }
figcaption { display: flex; align-items: center; gap: 6px; padding: 10px 12px 10px 18px; border-top: 1px solid var(--line); font-size: 13px; }
figcaption span { margin-right: auto; }
button { min-width: 34px; height: 34px; padding: 0 10px; border-radius: 9px; }
button:hover { background: rgba(255, 228, 224, .09); }
@media (max-width: 640px) { svg { height: 340px; } }
img { display: block; max-width: 100%; border-radius: 18px; border: 1px solid var(--line); }
</style>
