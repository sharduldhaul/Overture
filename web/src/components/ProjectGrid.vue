<script setup>
import { computed, onBeforeUnmount, ref } from "vue";
import { play } from "../sound.js";
import { AGENTS, ago, hours, plural } from "../store.js";
import FlipCard from "./FlipCard.vue";
import ParticleArt from "./ParticleArt.vue";
import ProjectPeek from "./ProjectPeek.vue";

const props = defineProps({ projects: { type: Array, required: true } });
// Shapes go round in alphabetical order, so neighbours differ and a project keeps its shape as the order changes.
const shapes = computed(() => new Map(props.projects.map((p) => p.name).sort().map((name, i) => [name, i])));
// Only the card being looked at draws its page.
const peek = ref("");
let timer = 0;
function look(name) {
  clearTimeout(timer);
  timer = setTimeout(() => { peek.value = name; }, name ? 170 : 500);
}
onBeforeUnmount(() => clearTimeout(timer));
const agents = (p) => Object.keys(p.agents).map((a) => AGENTS[a]).join(", ") || "None yet";
</script>

<template>
  <ol>
    <li v-for="(p, i) in projects" :key="p.name" :style="{ '--i': i }">
      <RouterLink :to="`/projects/${encodeURIComponent(p.name)}`" @mouseenter="play('hover'); look(p.name)" @mouseleave="look('')" @focus="look(p.name)" @blur="look('')" @click="play('go')">
        <FlipCard>
          <ParticleArt :name="p.name" :shape="shapes.get(p.name)" />
          <span class="front">
            <span class="top"><strong>{{ p.name }}</strong><span class="num soft">{{ String(i + 1).padStart(3, "0") }}</span></span>
            <span class="soft objective">{{ p.objective }}</span>
            <span class="foot"><i aria-hidden="true" />{{ ago(p.last) }}</span>
          </span>
          <template #back>
            <span class="rear">
              <span class="soft">Next</span>
              <strong>{{ p.next ? p.next.text : "Not set" }}</strong>
              <span class="view"><ProjectPeek v-if="peek === p.name" :name="p.name" /></span>
              <span class="rows">
                <span><span class="soft">This week</span><span class="num">{{ hours(p.hours_week) }}</span></span>
                <span><span class="soft">Agents</span>{{ agents(p) }}</span>
                <span><span class="soft">Queue</span>{{ plural(p.tasks.length, "open task") }}</span>
              </span>
            </span>
          </template>
        </FlipCard>
      </RouterLink>
    </li>
  </ol>
</template>

<style scoped>
ol { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 22px; padding-top: 32px; }
li { height: 410px; animation: rise .6s backwards; animation-delay: calc(var(--i) * 45ms); }
@keyframes rise { from { opacity: 0; transform: translateY(18px); } }
a { display: block; height: 100%; border-radius: 22px; }
a:focus-visible { border-radius: 22px; }
.front, .rear { position: absolute; inset: 0; display: flex; flex-direction: column; padding: 22px; }
.front { background: linear-gradient(light-dark(#f6eae8, #020101) 12%, light-dark(rgba(246, 234, 232, .74), rgba(2, 1, 1, .72)) 30%, transparent 48%, transparent 74%, light-dark(rgba(246, 234, 232, .92), rgba(2, 1, 1, .9)) 88%); }
.top { display: flex; justify-content: space-between; gap: 16px; }
strong { font-weight: 500; font-size: 21px; line-height: 1.18; letter-spacing: -.03em; overflow-wrap: anywhere; }
.top .num { font-size: 13px; padding-top: 3px; }
.objective { margin-top: 8px; font-size: 14px; line-height: 1.4; }
.foot { margin-top: auto; display: flex; align-items: center; gap: 10px; font-size: 14px; }
.foot i { width: 15px; height: 15px; border-radius: 50%; border: 2.5px dotted var(--ink); background: radial-gradient(var(--red) 28%, transparent 34%); }
.view { flex: 1; min-height: 0; position: relative; margin: 14px 0 10px; }
.rear strong { flex: none; font-size: 18px; margin-top: 4px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.rows { font-size: 13.5px; }
.rows > span { display: flex; justify-content: space-between; gap: 16px; padding: 5px 0; border-top: 1px solid var(--line); text-align: right; }
</style>
