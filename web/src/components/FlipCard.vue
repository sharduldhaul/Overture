<script setup>
// Adapted from Inspira UI (MIT, see INSPIRA-UI-LICENSE). Put it inside a link or button to flip on focus.
</script>

<template>
  <span class="flip">
    <span class="turn">
      <span class="face"><slot /></span>
      <span class="face back"><slot name="back" /></span>
    </span>
  </span>
</template>

<style scoped>
.flip, .turn, .face { display: block; height: 100%; }
.flip { perspective: 1200px; }
.turn { position: relative; transform-style: preserve-3d; transition: transform .6s cubic-bezier(.3, .8, .3, 1); }
.face {
  position: absolute; inset: 0; overflow: hidden; border-radius: 22px; background: #020101; border: 1px solid var(--line);
  -webkit-backface-visibility: hidden; backface-visibility: hidden;
}
.back { transform: rotateY(180deg); background: linear-gradient(160deg, #2a0709, #0a0304 70%); border-color: rgba(229, 56, 63, .35); }
@media (hover: hover) { .flip:hover .turn { transform: rotateY(180deg); } }
:focus-visible > .flip .turn { transform: rotateY(180deg); }
</style>
