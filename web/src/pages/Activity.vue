<script setup>
import { computed, ref, watch } from "vue";
import DayDots from "../charts/DayDots.vue";
import RadialDots from "../charts/RadialDots.vue";
import RippleButton from "../components/RippleButton.vue";
import Stars from "../components/Stars.vue";
import { play } from "../sound.js";
import { AGENTS, ago, compact, hours, plural, projects, remembered, store } from "../store.js";

const steps = (p) => p.hours.map((_, i) => Object.values(p.agents).reduce((sum, a) => sum + a.activity[i], 0));
const METRICS = {
  hours: { label: "Hours", daily: (p) => p.hours, format: hours, note: "Time tracked in Timewarrior." },
  tokens: {
    label: "Tokens", daily: (p) => p.tokens, format: compact,
    note: "Tokens read and written by Claude and Codex. Cache reads are left out, and AGY records none.",
  },
  steps: { label: "Steps", daily: steps, format: (n) => Math.round(n).toLocaleString(), note: "Prompts and responses in Claude, Codex and AGY." },
};
const metric = remembered("metric", "hours");
const measure = computed(() => METRICS[metric.value] ?? METRICS.hours);
const series = computed(() => projects.value.map((p) => ({ name: p.name, values: measure.value.daily(p) })));
const items = computed(() => series.value
  .map((s) => ({ name: s.name, value: s.values.reduce((a, b) => a + b, 0) }))
  .filter((d) => d.value > 0).sort((a, b) => b.value - a.value));
const total = computed(() => items.value.reduce((sum, d) => sum + d.value, 0));
const selected = ref("");
watch(items, (list) => {
  if (!list.some((d) => d.name === selected.value)) selected.value = list[0]?.name ?? "";
}, { immediate: true });

function select(name) {
  if (name === selected.value) return;
  selected.value = name;
  play("hover");
}
function measureBy(id) {
  metric.value = id;
  play("press");
}
</script>

<template>
  <div>
  <Stars />
  <div class="page">
    <header>
      <div>
        <h1>Activity</h1>
        <p class="soft">Last 28 days. {{ measure.note }}</p>
      </div>
      <div class="switch" role="group" aria-label="Measure">
        <RippleButton v-for="(m, id) in METRICS" :key="id" :active="measure === m" :aria-pressed="measure === m" @click="measureBy(id)">
          {{ m.label }}
        </RippleButton>
      </div>
    </header>
    <template v-if="items.length">
      <section class="split" aria-label="Share by project">
        <RadialDots :items="items" :selected="selected" :format="measure.format" @select="select" />
        <ul>
          <li v-for="d in items" :key="d.name">
            <button type="button" :class="{ on: d.name === selected }" :aria-pressed="d.name === selected"
              @pointerenter="select(d.name)" @focus="select(d.name)" @click="select(d.name)">
              <span>{{ d.name }}</span>
              <span class="num value">{{ measure.format(d.value) }}</span>
              <span class="num">{{ ((d.value / total) * 100).toFixed(1) }}%</span>
            </button>
          </li>
        </ul>
      </section>
      <section aria-label="By day">
        <DayDots :days="store.data.days" :series="series" :selected="selected" :format="measure.format" />
      </section>
    </template>
    <p v-else class="empty">Nothing recorded in the last 28 days.</p>
    <details v-if="store.data.unassigned.length" class="folders">
      <summary>{{ plural(store.data.unassigned.length, "folder") }} without a project</summary>
      <p class="soft">Agents worked here too. Add a folder to a project's paths in the settings file to count it.</p>
      <ul>
        <li v-for="f in store.data.unassigned" :key="f.path">
          <span>{{ f.path }}</span>
          <span class="soft">{{ Object.keys(f.agents).map((a) => AGENTS[a]).join(", ") }}, {{ ago(f.last) }}</span>
        </li>
      </ul>
    </details>
  </div>
  </div>
</template>

<style scoped>
header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: 20px 40px; }
header > div:first-child { flex: 1 1 340px; max-width: 60ch; }
h1 { font-size: clamp(34px, 5vw, 50px); line-height: 1.1; margin-bottom: 8px; }
.switch { display: flex; gap: 6px; }
.split { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 32px 72px; align-items: center; margin: 44px 0 56px; }
.split button { display: grid; grid-template-columns: 1fr auto 62px; gap: 18px; width: 100%; text-align: left; padding: 11px 14px; border-radius: 10px; color: var(--soft); transition: background .2s, color .2s; }
.split button .num { text-align: right; font-size: 14px; }
.split button.on { background: light-dark(rgba(65, 16, 16, .088), rgba(255, 228, 224, .07)); color: var(--ink); }
.value { opacity: .75; }
.folders { margin-top: 56px; font-size: 14px; }
.folders p { margin: 10px 0; }
.folders li { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 20px; padding: 7px 0; border-top: 1px solid var(--line); overflow-wrap: anywhere; }
@media (max-width: 800px) { .split { grid-template-columns: minmax(0, 1fr); margin: 28px 0 40px; } }
</style>
