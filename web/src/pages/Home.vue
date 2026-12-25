<script setup>
import { computed } from "vue";
import NeuralBackground from "../components/NeuralBackground.vue";
import OrbitMenu from "../components/OrbitMenu.vue";
import TitleText from "../components/TitleText.vue";
import TaskMarquee from "../components/TaskMarquee.vue";
import { activeCount, focus, hours, plural, store } from "../store.js";

const places = computed(() => [
  { to: "/projects", label: "Projects", note: plural(activeCount.value, "active project"), mark: "projects" },
  { to: "/activity", label: "Activity", note: `${hours(store.data.hours_week)} tracked this week`, mark: "activity" },
  { to: "/time", label: "Time and tasks", note: plural(store.data.tasks.length, "open task"), mark: "time" },
]);
</script>

<template>
  <div class="screen">
    <NeuralBackground />
    <div class="home">
      <TitleText text="Overture" class="title" />
      <OrbitMenu :places="places" />
    </div>
    <TaskMarquee v-if="!focus" />
  </div>
</template>

<style scoped>
.screen { overflow-x: clip; }
.home {
  position: relative; min-height: 100dvh; max-width: 1040px; margin: 0 auto; padding: 44px 0 72px;
  display: grid; grid-template-rows: auto 1fr; place-items: center; gap: 12px;
}
.title { max-width: 860px; padding: 0 18px; }
.title :deep(.fill) { height: clamp(84px, min(15vw, 22dvh), 176px); }
@media (max-width: 760px) { .home { padding: 64px 0 112px; } }
</style>
