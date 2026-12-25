<script setup>
// The home page's places as a ring of wedges under the dots. Hovering sends the same outlines
// outward as Inspira UI's ripple (MIT, see INSPIRA-UI-LICENSE).
import { ref } from "vue";
import { play } from "../sound.js";
import PlaceMark from "./PlaceMark.vue";
import Watcher from "./Watcher.vue";

const props = defineProps({ places: { type: Array, required: true } }); // { to, label, note, mark }
const active = ref(-1);
function enter(i) { active.value = i; play("hover"); }

// Drawn on a circle of radius 100 and scaled by CSS.
const INNER = 55;
const OUTER = 100;
const PITCH = 53 * Math.PI / 180;
const GAP = 5;
const CORNER = 6;
const middle = (i) => ((props.places.length - 1) / 2 - i) * PITCH; // from straight down, left to right
const at = (r, a) => [r * Math.sin(-a), r * Math.cos(a)];
const xy = ([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`;

/** A ring segment with rounded corners. Its sides run parallel to its neighbours', so the gap is even. */
function wedge(i) {
  const c = middle(i);
  const side = (r) => PITCH / 2 - Math.asin(GAP / 2 / r);
  const edge = (r, s) => at(r, c + s * side(r));
  const curve = (r, s) => at(r, c + s * (side(r) - CORNER / r));
  return `M${xy(curve(OUTER, 1))}A${OUTER} ${OUTER} 0 0 0 ${xy(curve(OUTER, -1))}Q${xy(edge(OUTER, -1))} ${xy(edge(OUTER - CORNER, -1))}`
    + `L${xy(edge(INNER + CORNER, -1))}Q${xy(edge(INNER, -1))} ${xy(curve(INNER, -1))}A${INNER} ${INNER} 0 0 1 ${xy(curve(INNER, 1))}`
    + `Q${xy(edge(INNER, 1))} ${xy(edge(INNER + CORNER, 1))}L${xy(edge(OUTER - CORNER, 1))}Q${xy(edge(OUTER, 1))} ${xy(curve(OUTER, 1))}Z`;
}
const words = (i) => { const [x, y] = at((INNER + OUTER) / 2 + 0.5, middle(i)); return { "--x": x / 100, "--y": y / 100 }; };
</script>

<template>
  <div class="orbit">
    <Watcher class="dots" />
    <nav aria-label="Pages">
      <RouterLink v-for="(p, i) in places" :key="p.to" :to="p.to" @pointerenter="enter(i)" @pointerleave="active = -1" @focus="active = i" @blur="active = -1" @click="play('go')">
        <svg viewBox="-100 0 200 100" aria-hidden="true">
          <Transition name="fade">
            <g v-if="active === i"><path v-for="n in 5" :key="n" class="wave" :d="wedge(i)" :style="{ '--n': n - 1 }" /></g>
          </Transition>
          <path class="face" :d="wedge(i)" />
        </svg>
        <span class="words" :style="words(i)"><PlaceMark :name="p.mark" class="mark" /><span class="label">{{ p.label }}</span><span class="soft">{{ p.note }}</span></span>
      </RouterLink>
    </nav>
  </div>
</template>

<style scoped>
/* --r is the outer radius: as large as the window allows. */
.orbit { --r: clamp(140px, min((78dvh - 150px) * .645, 50vw - 14px), 312px); --cube: calc(var(--r) * .34); position: relative; width: calc(var(--r) * 2); height: calc(var(--r) * 1.55); }
.dots { position: absolute; left: 50%; top: 0; width: calc(var(--r) * 1.04); height: calc(var(--r) * 1.04); margin-top: calc(var(--r) * .03); translate: -50%; }
nav { position: absolute; inset: calc(var(--r) * .55) 0 0; pointer-events: none; }
a { position: absolute; inset: 0; outline: none; }
a > svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
path { stroke-width: 1px; vector-effect: non-scaling-stroke; }
.face { fill: var(--glass); stroke: var(--line); pointer-events: fill; transition: fill .4s, stroke .4s; }
a:hover .face, a:focus-visible .face { fill: light-dark(rgba(240, 140, 136, .62), rgba(44, 13, 15, .72)); stroke: light-dark(rgba(196, 22, 31, .51), rgba(229, 56, 63, .6)); }
a:focus-visible .face { stroke: var(--red); stroke-width: 2px; }
.words { position: absolute; left: calc(50% + var(--x) * var(--r)); top: calc(var(--y) * var(--r)); translate: -50% -50%; width: calc(var(--r) * .52); text-align: center; line-height: 1.3; }
/* The symbol stands for the name, which is still read aloud. Phones show the name instead of the note. */
.mark { display: block; width: clamp(34px, calc(var(--r) * .17), 52px); margin: 0 auto 6px; }
.label { position: absolute; width: 1px; height: 1px; margin: 0; overflow: hidden; clip-path: inset(50%); }
.words .soft { display: block; font-size: clamp(12.5px, calc(var(--r) * .046), 14.5px); text-wrap: balance; }
/* 49 beats a minute: one line leaves on every beat, and each of the five lives for five beats. */
.wave { --beat: calc(60s / 49); fill: none; stroke: var(--red); opacity: 0; transform-box: fill-box; transform-origin: center; animation: travel calc(var(--beat) * 5) cubic-bezier(.2, .55, .5, 1) calc(var(--beat) * var(--n)) infinite; }
@keyframes travel { from { transform: scale(1); opacity: .6; } to { transform: scale(1.24); opacity: 0; } }
.fade-leave-active { transition: opacity .7s; } .fade-leave-to { opacity: 0; }
@media (max-width: 640px) { .words .soft { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); } .mark { margin-bottom: 4px; } .label { display: block; position: static; width: auto; height: auto; clip-path: none; font-size: 12.5px; font-weight: 500; } .words { width: calc(var(--r) * .38); line-height: 1.2; } }
</style>
