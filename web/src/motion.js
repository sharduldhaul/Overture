import { watch } from "vue";
import { theme } from "./theme.js";

const still = matchMedia("(prefers-reduced-motion: reduce)");
export const reducedMotion = () => still.matches;

/** Run draw(seconds) at a limited rate. Pauses in hidden tabs; draws one frame under reduced motion. */
export function animate(draw, fps = 30) {
  let id = 0;
  let last = -1e9;
  const tick = (now) => {
    id = requestAnimationFrame(tick);
    if (now - last < 1000 / fps - 2) return;
    last = now;
    draw(now / 1000);
  };
  if (reducedMotion()) {
    draw(20);
    return watch(theme, () => draw(20));
  }
  id = requestAnimationFrame(tick);
  return () => cancelAnimationFrame(id);
}

/** Size a 2D canvas to its box and call back whenever the box changes. */
export function fit(canvas, onResize, maxRatio = 2) {
  const ctx = canvas.getContext("2d");
  const observer = new ResizeObserver(() => {
    const ratio = Math.min(devicePixelRatio || 1, maxRatio);
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    canvas.width = w * ratio;
    canvas.height = h * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    onResize(w, h);
  });
  observer.observe(canvas);
  return { ctx, stop: () => observer.disconnect() };
}

/** Small repeatable random generator, so a project always gets the same drawing. */
export function seeded(text) {
  let h = 2166136261;
  for (const c of text) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
