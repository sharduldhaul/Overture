<script setup>
// Based on Inspira UI's ripple (MIT, see INSPIRA-UI-LICENSE): here the outlines
// only ever travel outward, and only while the card is hovered or focused.
import { ref } from "vue";
import { play } from "../sound.js";

defineProps({ to: { type: String, required: true }, label: { type: String, required: true }, note: { type: String, default: "" } });
const active = ref(false);
function enter() { active.value = true; play("hover"); }
</script>

<template>
  <RouterLink :to="to" class="card" @pointerenter="enter" @pointerleave="active = false" @focus="active = true" @blur="active = false" @click="play('go')">
    <Transition name="fade">
      <span v-if="active" class="waves" aria-hidden="true"><i v-for="n in 4" :key="n" :style="{ animationDelay: `${(n - 1) * 1.5}s` }" /></span>
    </Transition>
    <span class="face glass"><span class="label">{{ label }}</span><span class="soft">{{ note }}</span></span>
  </RouterLink>
</template>

<style scoped>
.card { position: relative; display: block; border-radius: 22px; }
.card:focus-visible { outline-offset: 0; border-radius: 22px; }
.face { position: relative; display: block; height: 100%; padding: 20px 24px; border-radius: 22px; transition: border-color .4s, background .4s; }
.card:hover .face, .card:focus-visible .face { border-color: rgba(229, 56, 63, .6); background: rgba(44, 13, 15, .72); }
.label { display: block; font-size: 19px; font-weight: 500; letter-spacing: -.025em; }
.waves { position: absolute; inset: 0; pointer-events: none; }
.waves i { position: absolute; inset: 0; border: 1px solid var(--red); border-radius: 22px; opacity: 0; animation: travel 6s linear infinite; }
@keyframes travel {
  from { inset: 0; border-radius: 22px; opacity: .6; }
  to { inset: -50px; border-radius: 66px; opacity: 0; }
}
.fade-leave-active { transition: opacity .7s; } .fade-leave-to { opacity: 0; }
@media (max-width: 760px) {
  .face { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; padding: 14px 18px; }
  .label { font-size: 17px; } .face .soft { font-size: 13px; text-align: right; }
}
</style>
