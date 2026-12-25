<script setup>
// The idea comes from Inspira UI's video text (MIT, see INSPIRA-UI-LICENSE),
// with a live shader where the original plays a video.
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { startShader } from "./shader.js";

const props = defineProps({ text: { type: String, required: true } });
const box = ref(null);
const canvas = ref(null);
const mask = ref("");
let stop = null;
let observer = null;

// The darkest colour stays bright enough to read on black.
const FRAGMENT = `
varying vec2 vUv;
uniform float u_time;
uniform float u_ratio;
void main() {
  vec2 p = vec2(vUv.x * u_ratio, vUv.y) * 1.5;
  float t = u_time * .16;
  for (int i = 1; i < 6; i++) {
    float f = float(i);
    p.x += .55 / f * sin(f * p.y * 1.4 + t + f * 1.7);
    p.y += .5 / f * cos(f * p.x * 1.2 - t * .8 + f);
  }
  float n = .5 + .5 * sin(p.x * 1.6 + p.y * 2.2);
  vec3 c = mix(vec3(.6, .03, .06), vec3(.93, .17, .2), smoothstep(.1, .75, n));
  c = mix(c, vec3(1., .9, .87), smoothstep(.86, 1., n) * .85);
  gl_FragColor = vec4(c, 1.);
}`;

async function cut() {
  await document.fonts.load('600 100px "Geist Variable"', props.text).catch(() => {});
  if (!box.value) return;
  const { clientWidth: w, clientHeight: h } = box.value;
  if (!w || !h) return;
  const ratio = Math.min(devicePixelRatio || 1, 2);
  const stencil = document.createElement("canvas");
  stencil.width = w * ratio;
  stencil.height = h * ratio;
  const ctx = stencil.getContext("2d");
  ctx.scale(ratio, ratio);
  const font = (size) => {
    ctx.font = `600 ${size}px "Geist Variable", "Helvetica Neue", sans-serif`;
    ctx.letterSpacing = `${-size * 0.028}px`;
  };
  font(100);
  const size = Math.min(h * 0.98, (w / ctx.measureText(props.text).width) * 98);
  font(size);
  ctx.textAlign = "center";
  const m = ctx.measureText(props.text);
  ctx.fillText(props.text, w / 2, h / 2 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
  mask.value = `url(${stencil.toDataURL()})`;
}

watch(() => props.text, cut);
onMounted(() => {
  stop = startShader(canvas.value, FRAGMENT, { scale: 0.6, fps: 30 });
  observer = new ResizeObserver(cut);
  observer.observe(box.value);
});
onBeforeUnmount(() => { stop?.(); observer?.disconnect(); });
</script>

<template>
  <h1>
    <span class="sr">{{ text }}</span>
    <span ref="box" class="fill" :class="{ ready: mask }" :style="{ maskImage: mask, WebkitMaskImage: mask }" aria-hidden="true">
      <canvas ref="canvas" />
    </span>
  </h1>
</template>

<style scoped>
h1 { width: 100%; }
.fill {
  display: block; width: 100%; height: clamp(84px, 15vw, 176px); opacity: 0; transition: opacity .9s;
  background: linear-gradient(100deg, #b0121b, #ee3a40); mask-size: 100% 100%; -webkit-mask-size: 100% 100%;
}
.ready { opacity: 1; }
canvas { display: block; width: 100%; height: 100%; }
/* Multiplied with red, the shader's pale highlights stay readable on the light theme. */
[data-theme=light] .fill { background: #d63a44; } [data-theme=light] canvas { mix-blend-mode: multiply; }
</style>
