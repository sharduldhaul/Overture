<script setup>
import { computed } from "vue";
import NeuralBackground from "../components/NeuralBackground.vue";
import RippleCard from "../components/RippleCard.vue";
import TitleText from "../components/TitleText.vue";
import Watcher from "../components/Watcher.vue";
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
    <div class="home">
      <TitleText text="Overture" class="title" />
      <Watcher class="middle" />
      <nav aria-label="Pages" :class="{ aside: !focus }"><RippleCard v-for="place in places" :key="place.to" v-bind="place" /></nav>
    </div>
    <TaskMarquee v-if="!focus" />
  </div>
</template>

<style scoped>
.screen { overflow-x: clip; }
.home {
  position: relative; min-height: 100dvh; max-width: 1040px; margin: 0 auto; padding: 60px 24px 104px;
  display: grid; grid-template-rows: auto minmax(250px, 1fr) auto; justify-items: center; gap: 12px;
}
.title { max-width: 860px; }
.middle { max-width: 520px; }
nav { width: 100%; display: grid; grid-template-columns: repeat(3, 1fr); gap: 44px; transition: padding .45s cubic-bezier(.3, .8, .3, 1), gap .45s cubic-bezier(.3, .8, .3, 1); }
/* Make room for the open updates panel in the corner. */
@media (min-width: 1100px) { .aside { padding-right: max(0px, 900px - 50vw); gap: 24px; } }
@media (max-width: 760px) {
  .home { padding: 64px 18px 96px; }
  nav { grid-template-columns: 1fr; gap: 12px; max-width: 460px; }
}
</style>
