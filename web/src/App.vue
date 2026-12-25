<script setup>
import FocusStack from "./components/FocusStack.vue";
import MorphTabs from "./components/MorphTabs.vue";
import QuickActions from "./components/QuickActions.vue";
import SearchBar from "./components/SearchBar.vue";
import ThemeButton from "./components/ThemeButton.vue";
import { play, wake } from "./sound.js";
import { sound, store } from "./store.js";

const TABS = [
  { to: "/projects", label: "Projects" }, { to: "/activity", label: "Activity" }, { to: "/time", label: "Time", more: " and tasks" },
];

function toggleSound() {
  if (sound.value) play("off");
  sound.value = !sound.value;
  wake();
  play("on");
}
</script>

<template>
  <header v-if="$route.name !== 'diagram'" class="bar" :class="{ home: $route.name === 'home' }">
    <RouterLink v-if="$route.name !== 'home'" to="/" class="mark" @click="play('go')">Overture</RouterLink>
    <MorphTabs v-if="$route.name !== 'home'" :tabs="TABS" class="tabs" />
    <SearchBar v-if="store.data" class="find" />
    <ThemeButton />
    <button type="button" class="sound" :aria-pressed="sound" aria-label="Sound" :title="sound ? 'Sound on' : 'Sound off'" @click="toggleSound">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M4 10v4h3.5L12 18V6L7.5 10z" />
        <path v-if="sound" d="M15.5 9.5a4 4 0 0 1 0 5M18 7a7.5 7.5 0 0 1 0 10" />
        <path v-else d="m16 10 4 4m0-4-4 4" />
      </svg>
    </button>
  </header>
  <p v-if="store.error" class="error" role="alert">{{ store.error }}</p>
  <main v-if="store.data">
    <RouterView v-slot="{ Component, route }">
      <Transition name="page" mode="out-in"><component :is="Component" :key="route.path" /></Transition>
    </RouterView>
  </main>
  <p v-else-if="!store.error" class="loading" role="status">Reading your logs. The first run can take a minute.</p>
  <template v-if="store.data && $route.name !== 'diagram'"><QuickActions /><FocusStack /></template>
</template>

<style scoped>
.bar { position: fixed; inset: 0 0 auto; z-index: 20; display: flex; align-items: center; gap: 10px; padding: 16px 26px; pointer-events: none; }
.bar:not(.home) { background: linear-gradient(light-dark(rgba(232, 209, 205, .94), rgba(5, 3, 4, .92)) 45%, transparent); padding-bottom: 34px; }
.bar > * { pointer-events: auto; }
.bar > button + button { margin-left: -6px; }
.mark { font-weight: 500; font-size: 17px; letter-spacing: -.03em; }
.tabs, .home .find { margin-left: auto; } .tabs { margin-right: 10px; }
.sound { color: var(--soft); padding: 8px; line-height: 0; }
.sound:hover { color: var(--ink); }
.error { position: fixed; z-index: 21; top: 74px; left: 50%; translate: -50%; background: var(--ink); color: light-dark(#e7cfcc, #1a0506); padding: 9px 16px; border-radius: 10px; width: max-content; max-width: 90vw; }
.loading { display: grid; place-items: center; min-height: 100dvh; color: var(--soft); padding: 24px; text-align: center; }
.page-enter-active, .page-leave-active { transition: opacity .22s, translate .22s; }
.page-enter-from { opacity: 0; translate: 0 8px; } .page-leave-to { opacity: 0; }
@media (max-width: 640px) { .bar { gap: 2px; padding: 12px 14px 12px 16px; } .tabs { margin-right: 2px; } .mark { font-size: 16px; } }
/* Small phones have no room for every button beside the tabs. */
@media (max-width: 440px) { .bar:not(.home) .sound { display: none; } }
</style>
