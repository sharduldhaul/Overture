<script setup>
// After Inspira UI's Screw Text (MIT, see INSPIRA-UI-LICENSE), with CSS transitions in place of motion-v.
// Each letter is two sides of a box; hovering turns the boxes one after another.
import { computed } from "vue";

const props = defineProps({ text: { type: String, required: true }, as: { type: String, default: "span" } });
const words = computed(() => {
  let i = 0;
  return props.text.split(" ").map((word) => [...word].map((letter) => ({ letter, i: i++ })));
});
// Long names turn in the same time as short ones.
const wait = computed(() => `${Math.min(34, 420 / props.text.length)}ms`);
</script>

<template>
  <component :is="as" class="screw" :style="{ '--wait': wait }">
    <span class="sr">{{ text }}</span>
    <span aria-hidden="true"><template v-for="(word, w) in words" :key="w"><span class="word"><span v-for="l in word" :key="l.i" class="box" :style="{ '--i': l.i }"><span class="front">{{ l.letter }}</span><span class="side">{{ l.letter }}</span></span></span>{{ " " }}</template></span>
  </component>
</template>

<style scoped>
.word { display: inline-block; white-space: nowrap; }
.box { position: relative; display: inline-block; transform-style: preserve-3d; transform: perspective(900px) rotateY(90deg) translateX(50%) rotateY(-90deg); transition: transform .3s ease-out; }
.front, .side { display: block; -webkit-backface-visibility: hidden; backface-visibility: hidden; }
.front { transform: rotateY(-90deg) translateX(50%) rotateY(90deg); }
.side { position: absolute; inset: 0; color: var(--red); transform: rotateY(-180deg) translateX(50%) rotateY(90deg); }
@media (hover: hover) {
  .screw:hover .box { transform: perspective(900px) rotateY(90deg) translateX(50%) rotateY(0deg); transition: transform .62s var(--spring); transition-delay: calc(var(--i) * var(--wait)); }
}
@media (prefers-reduced-motion: reduce) { .screw:hover .box { transform: perspective(900px) rotateY(90deg) translateX(50%) rotateY(-90deg); } }
</style>
