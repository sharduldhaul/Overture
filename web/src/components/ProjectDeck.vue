<script setup>
// After Inspira UI's Fey cards (MIT, see INSPIRA-UI-LICENSE), with live project cards in place of images.
import { computed, ref } from "vue";
import { play } from "../sound.js";
import { ago } from "../store.js";
import ScrewText from "./ScrewText.vue";

const props = defineProps({ projects: { type: Array, required: true } });
const lit = ref(0);
const row = ref(null);
const current = computed(() => props.projects[Math.min(lit.value, props.projects.length - 1)]);

function light(i) {
  if (i === lit.value) return;
  lit.value = i;
  play("hover");
}
function move(event, step) {
  const next = Math.min(props.projects.length - 1, Math.max(0, lit.value + step));
  event.preventDefault();
  row.value.querySelectorAll("a")[next].focus();
}
function scrolled(event) {
  // On a touch screen, scrolling lights the cards in turn.
  if (matchMedia("(hover: hover)").matches) return;
  const { scrollLeft, scrollWidth, clientWidth } = event.target;
  if (scrollWidth > clientWidth) light(Math.round((scrollLeft / (scrollWidth - clientWidth)) * (props.projects.length - 1)));
}
</script>

<template>
  <div>
    <div class="scroll" @scroll.passive="scrolled">
      <ol ref="row" :style="{ '--n': projects.length }" @keydown.right="move($event, 1)" @keydown.left="move($event, -1)">
        <li v-for="(p, i) in projects" :key="p.name" :class="{ lit: i === lit, after: i > lit }" :style="{ '--i': i }"
          @mouseenter="light(i)">
          <RouterLink :to="`/projects/${encodeURIComponent(p.name)}`" :tabindex="i === lit ? 0 : -1"
            @focus="light(i)" @click="play('go')">
            <span class="num">{{ String(i + 1).padStart(3, "0") }}</span>
            <span class="name">{{ p.name }}</span>
          </RouterLink>
        </li>
      </ol>
    </div>
    <div class="about">
      <ScrewText as="h2" :key="current.name" :text="current.name" />
      <p>{{ current.next ? current.next.text : "No next step set" }}</p>
      <p class="soft">{{ ago(current.last) }}</p>
    </div>
  </div>
</template>

<style scoped>
.scroll { overflow-x: auto; scrollbar-width: none; padding: 44px 0 36px; }
ol { --gap: 58px; --w: 196px; position: relative; height: 372px; margin: 0 auto; width: calc((var(--n) - 1) * var(--gap) + var(--w) + 90px); }
li { position: absolute; top: 0; left: calc(var(--i) * var(--gap)); width: var(--w); height: 100%; animation: deal .9s var(--spring) backwards; animation-delay: calc(var(--i) * 35ms); }
@keyframes deal { from { transform: translateX(calc(var(--i) * var(--gap) * -1)); opacity: 0; } }
a {
  display: flex; flex-direction: column; justify-content: space-between; height: 100%; padding: 16px 14px; border-radius: 18px;
  transform: skewY(-7deg); background: linear-gradient(100deg, light-dark(rgba(246, 234, 232, .96), rgba(38, 24, 25, .9)), light-dark(rgba(225, 202, 199, .94), rgba(12, 6, 7, .86)));
  border: 1px solid var(--line); box-shadow: -14px 0 30px light-dark(rgba(87, 40, 38, .16), rgba(0, 0, 0, .45)); color: var(--soft);
  transition: transform .55s var(--spring), background .3s, border-color .3s, color .3s;
}
.after a { transform: translateX(84px) skewY(-7deg); }
.lit a { color: var(--pale); background: linear-gradient(100deg, #a30d17, #3b0509); border-color: rgba(255, 120, 120, .4); }
a:focus-visible { border-radius: 18px; }
.num { font-size: 12px; }
.name { writing-mode: vertical-rl; rotate: 180deg; align-self: flex-start; font-size: 19px; letter-spacing: -.02em; white-space: nowrap; max-height: 300px; overflow: hidden; text-overflow: ellipsis; }
.about { text-align: center; min-height: 168px; }
h2 { font-size: clamp(34px, 6vw, 60px); line-height: 1.08; letter-spacing: -.045em; }
.about p { margin: 12px auto 0; max-width: 52ch; }
.about .soft { margin-top: 2px; }
@media (max-width: 640px) { ol { --gap: 52px; --w: 150px; height: 300px; margin: 0; } .name { font-size: 17px; max-height: 236px; } }
</style>
