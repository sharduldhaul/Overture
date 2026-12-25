<script setup>
import { computed, ref } from "vue";
import { play } from "../sound.js";
import { ago, hours } from "../store.js";

const props = defineProps({ projects: { type: Array, required: true } });
const query = ref("");
const rows = computed(() => {
  const q = query.value.trim().toLowerCase();
  return props.projects.map((p, i) => ({ p, n: String(i + 1).padStart(3, "0") }))
    .filter(({ p }) => !q || [p.name, p.objective, p.next?.text].some((t) => t?.toLowerCase().includes(q)));
});
</script>

<template>
  <div class="list">
    <input v-model="query" type="search" placeholder="Filter projects" aria-label="Filter projects">
    <ol>
      <li v-for="{ p, n } in rows" :key="p.name">
        <RouterLink :to="`/projects/${encodeURIComponent(p.name)}`" @mouseenter="play('hover')" @click="play('go')">
          <span class="num soft">{{ n }}</span>
          <strong>{{ p.name }}</strong>
          <span class="soft next">{{ p.next ? p.next.text : "No next step set" }}</span>
          <span class="soft when">{{ ago(p.last) }}</span>
          <span class="num hours">{{ hours(p.hours_week) }}<span class="sr"> this week</span></span>
        </RouterLink>
      </li>
    </ol>
    <p v-if="!rows.length" class="empty">No project matches “{{ query }}”.</p>
  </div>
</template>

<style scoped>
.list { padding-top: 32px; }
input { width: 100%; background: none; border: 0; border-bottom: 1px solid var(--line); padding: 12px 0; border-radius: 0; outline: none; }
input::placeholder { color: var(--soft); }
input:focus { border-color: var(--red); }
a { display: grid; grid-template-columns: 44px minmax(150px, 1.1fr) 2fr 110px 62px; gap: 18px; align-items: baseline; padding: 15px 0; border-bottom: 1px solid var(--line); transition: padding .25s, background .25s; }
strong { font-weight: 500; font-size: 17px; letter-spacing: -.02em; }
.num { font-size: 13px; }
.next { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.when, .hours { text-align: right; font-size: 14px; }
a:hover, a:focus-visible { padding-left: 12px; background: linear-gradient(90deg, light-dark(rgba(181, 18, 27, .144), rgba(138, 10, 18, .45)), transparent 70%); }
@media (max-width: 720px) {
  a { grid-template-columns: 34px 1fr auto; gap: 2px 10px; }
  .next { grid-column: 2 / -1; grid-row: 2; white-space: normal; } .when { display: none; }
}
</style>
