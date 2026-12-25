<script setup>
// Inspira UI's Flip Card and Direction Aware Hover together (MIT, see INSPIRA-UI-LICENSE):
// the card turns away from the side the pointer came in by, then leans with it.
// Put it inside a link or button so it also turns on focus.
import { ref } from "vue";

const card = ref(null);
const from = ref("left");
let left = 0;

function enter(event) {
  // Keep the old direction while the card is still turning back.
  if (event.pointerType !== "mouse" || performance.now() - left < 520) return;
  const { width, height, x, y } = card.value.getBoundingClientRect();
  const across = (event.clientX - x) / width - 0.5;
  const down = (event.clientY - y) / height - 0.5;
  from.value = Math.abs(across) > Math.abs(down) ? (across < 0 ? "left" : "right") : (down < 0 ? "top" : "bottom");
}
function lean(event) {
  if (event.pointerType !== "mouse") return;
  const { width, height, x, y } = card.value.getBoundingClientRect();
  card.value.style.setProperty("--x", ((event.clientX - x) / width - 0.5).toFixed(3));
  card.value.style.setProperty("--y", ((event.clientY - y) / height - 0.5).toFixed(3));
}
function leave() {
  left = performance.now();
  card.value.style.setProperty("--x", 0);
  card.value.style.setProperty("--y", 0);
}
</script>

<template>
  <span ref="card" class="flip" :class="`from-${from}`" @pointerenter="enter" @pointermove="lean" @pointerleave="leave">
    <span class="lean"><span class="turn">
      <span class="face"><slot /></span>
      <span class="face back"><slot name="back" /></span>
    </span></span>
  </span>
</template>

<style scoped>
.flip, .lean, .turn, .face { display: block; height: 100%; }
.flip { perspective: 1100px; --x: 0; --y: 0; }
.lean { transform-style: preserve-3d; transform: rotateY(calc(var(--x) * 13deg)) rotateX(calc(var(--y) * -13deg)); transition: transform .25s ease-out; }
.turn { position: relative; transform-style: preserve-3d; transition: transform .6s cubic-bezier(.3, .8, .3, 1); }
.face {
  position: absolute; inset: 0; overflow: hidden; border-radius: 22px; background: light-dark(#f6eae8, #020101); border: 1px solid var(--line);
  -webkit-backface-visibility: hidden; backface-visibility: hidden;
}
.back { background: linear-gradient(160deg, light-dark(#dcc5c2, #2a0709), light-dark(#f6eae8, #0a0304) 70%); border-color: light-dark(rgba(196, 22, 31, .297), rgba(229, 56, 63, .35)); }
.from-left { --turn: rotateY(180deg); } .from-right { --turn: rotateY(-180deg); }
.from-top { --turn: rotateX(-180deg); } .from-bottom { --turn: rotateX(180deg); }
.back { transform: var(--turn); }
@media (hover: hover) { .flip:hover .turn { transform: var(--turn); } }
:focus-visible > .flip .turn { transform: var(--turn); }
@media (prefers-reduced-motion: reduce) { .lean { transform: none; } }
</style>
