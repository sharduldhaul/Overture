<script setup>
// Adapted from Inspira UI's neural background (MIT, see INSPIRA-UI-LICENSE).
import { onBeforeUnmount, onMounted, ref } from "vue";
import { startShader } from "./shader.js";

defineProps({ dim: Boolean });
const canvas = ref(null);
let stop = null;

const FRAGMENT = `
varying vec2 vUv;
uniform float u_time;
uniform float u_ratio;
vec2 rotate(vec2 uv, float th) { return mat2(cos(th), sin(th), -sin(th), cos(th)) * uv; }
float neuro(vec2 uv, float t) {
  vec2 acc = vec2(0.), res = vec2(0.);
  float scale = 8.;
  for (int j = 0; j < 15; j++) {
    uv = rotate(uv, 1.);
    acc = rotate(acc, 1.);
    vec2 layer = uv * scale + float(j) + acc - t;
    acc += sin(layer);
    res += (.5 + .5 * cos(layer)) / scale;
    scale *= 1.2;
  }
  return res.x + res.y;
}
void main() {
  vec2 uv = .42 * vUv;
  uv.x *= u_ratio;
  float n = neuro(uv, u_time * .07);
  n = 1.2 * pow(n, 3.);
  n += pow(n, 10.);
  n = max(0., n - .42) * (1.15 - length(vUv - .5));
  gl_FragColor = vec4(vec3(.6, .035, .055) * (1. - exp(-n * 1.1)), 1.);
}`;

onMounted(() => { stop = startShader(canvas.value, FRAGMENT, { scale: 0.4, fps: 24 }); });
onBeforeUnmount(() => stop?.());
</script>

<template>
  <div class="neural" :class="{ dim }" aria-hidden="true"><canvas ref="canvas" /></div>
</template>

<style scoped>
.neural { position: fixed; inset: 0; overflow: hidden; pointer-events: none; mix-blend-mode: screen; opacity: .8; }
.neural.dim { opacity: .3; }
/* On the light theme the same threads are printed instead of glowing. */
[data-theme=light] .neural { mix-blend-mode: multiply; opacity: .53; } [data-theme=light] .neural.dim { opacity: .31; }
[data-theme=light] canvas { filter: blur(9px) invert(1) hue-rotate(180deg); }
/* The blur is the frosted glass; the canvas overflows so blurred edges stay out of view. */
canvas { position: absolute; inset: -40px; width: calc(100% + 80px); height: calc(100% + 80px); filter: blur(9px); }
</style>
