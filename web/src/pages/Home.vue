<script setup>
import { computed } from "vue";
import NeuralBackground from "../components/NeuralBackground.vue";
import OrbitMenu from "../components/OrbitMenu.vue";
import TitleText from "../components/TitleText.vue";
import TaskMarquee from "../components/TaskMarquee.vue";
import { activeCount, focus, hours, plural, store } from "../store.js";

const places = computed(() => [
  { to: "/projects", label: "Projects", note: `${activeCount.value} active in the last 7 days` },
  { to: "/activity", label: "Activity", note: `${hours(store.data.hours_week)} tracked this week` },
  { to: "/time", label: "Time and tasks", note: plural(store.data.tasks.length, "open task") },
]);
</script>

<template>
  <div class="screen">
    <NeuralBackground />
    <div class="home" :class="{ aside: !focus }">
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
  display: grid; grid-template-rows: auto 1fr; place-items: center; gap: 12px; transition: translate .45s cubic-bezier(.3, .8, .3, 1);
}
.title { max-width: 860px; padding: 0 18px; }
.title :deep(.fill) { height: clamp(84px, min(15vw, 22dvh), 176px); }
/* Make room for the open updates panel in the corner. */
@media (min-width: 1100px) { .aside { translate: calc(-1 * max(0px, 402px + min((78dvh - 150px) * .645, 312px) - 50vw)); } }
@media (max-width: 760px) { .home { padding: 64px 0 112px; } }
</style>
