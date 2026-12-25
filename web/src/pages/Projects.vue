<script setup>
import { onMounted } from "vue";
import { useRoute } from "vue-router";
import NeuralBackground from "../components/NeuralBackground.vue";
import ProjectDeck from "../components/ProjectDeck.vue";
import ProjectGrid from "../components/ProjectGrid.vue";
import ProjectList from "../components/ProjectList.vue";
import RippleButton from "../components/RippleButton.vue";
import { play } from "../sound.js";
import { projects, view } from "../store.js";

const VIEWS = { deck: ["Deck", ProjectDeck], grid: ["Grid", ProjectGrid], list: ["List", ProjectList] };
const route = useRoute();
if (!(view.value in VIEWS)) view.value = "deck";
onMounted(() => { if (route.query.view in VIEWS) view.value = route.query.view; });

function choose(name) {
  if (view.value === name) return;
  view.value = name;
  play("press");
}
</script>

<template>
  <div>
    <NeuralBackground dim />
    <div class="page" :class="view">
      <h1 class="sr">Projects</h1>
      <div v-if="projects.length" class="switch" role="group" aria-label="How to show projects">
        <RippleButton v-for="([label], name) in VIEWS" :key="name" :active="view === name" @click="choose(name)">{{ label }}</RippleButton>
      </div>
      <component :is="VIEWS[view][1]" v-if="projects.length" :projects="projects" />
      <p v-else class="empty">No projects yet. Add them to ~/.config/overture/config.json.</p>
    </div>
  </div>
</template>

<style scoped>
.page { min-height: 100dvh; }
.deck { display: flex; flex-direction: column; justify-content: center; padding-top: 84px; padding-bottom: 84px; }
.switch { display: flex; justify-content: center; gap: 6px; }
</style>
