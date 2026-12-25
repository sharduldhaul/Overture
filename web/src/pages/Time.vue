<script setup>
import { computed } from "vue";
import TaskStack from "../components/TaskStack.vue";
import { hours, store } from "../store.js";

const clock = (ts) => new Date(ts * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

const days = computed(() => {
  const groups = new Map();
  for (const e of store.data.entries) {
    const key = new Date(e.start * 1000).toDateString();
    if (!groups.has(key)) groups.set(key, { key, items: [], total: 0 });
    const group = groups.get(key);
    const length = (e.end - e.start) / 3600;
    group.total += length;
    group.items.push({
      title: e.text, note: `${clock(e.start)} to ${e.running ? "now" : clock(e.end)}${e.project ? `, ${e.project}` : ""}`,
      meta: hours(length), lit: e.running,
    });
  }
  return [...groups.values()].slice(0, 7).map((g) => ({
    ...g, label: `${new Date(g.key).toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" })}, ${hours(g.total)}`,
  }));
});
const queues = computed(() => {
  const groups = new Map();
  for (const t of store.data.tasks) {
    const name = t.project || "No project";
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push({ title: t.text, note: [t.started && "Started", ...t.tags].filter(Boolean).join(", "), lit: t.started });
  }
  return [...groups].map(([name, items]) => ({ name, items: items.sort((a, b) => Number(b.lit) - Number(a.lit)) }));
});
</script>

<template>
  <div class="page">
    <h1 class="sr">Time and tasks</h1>
    <div class="two">
      <section aria-labelledby="time">
        <h2 id="time">Time</h2><p class="soft">From <code>timew summary</code></p>
        <div v-for="d in days" :key="d.key" class="group">
          <h3 v-if="d.items.length < 2">{{ d.label }}</h3><TaskStack :items="d.items" :label="d.label" />
        </div>
        <p v-if="!days.length" class="empty">Nothing tracked in the last 28 days.</p>
      </section>
      <section aria-labelledby="tasks">
        <h2 id="tasks">Tasks</h2><p class="soft">From <code>task list</code></p>
        <div v-for="q in queues" :key="q.name" class="group">
          <h3 v-if="q.items.length < 2">{{ q.name }}</h3><TaskStack :items="q.items" :label="q.name" />
        </div>
        <p v-if="!queues.length" class="empty">No open tasks.</p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 72px; }
code { font-family: var(--mono); font-size: 13px; }
.group { margin-top: 30px; }
h3 { font-size: 13px; font-weight: 400; color: var(--soft); letter-spacing: 0; margin-bottom: 10px; }
@media (max-width: 860px) { .two { grid-template-columns: 1fr; gap: 56px; } }
</style>
