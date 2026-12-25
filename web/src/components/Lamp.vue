<script setup>
// A compact red take on Inspira UI's lamp effect (MIT, see INSPIRA-UI-LICENSE).
</script>

<template>
  <div class="lamp">
    <div class="light" aria-hidden="true"><i class="beam" /><i class="glow" /><i class="line" /></div>
    <div class="name"><slot /></div>
  </div>
</template>

<style scoped>
.lamp { position: relative; height: 300px; display: grid; justify-items: center; align-content: start; padding-top: 118px; text-align: center; }
.light { position: absolute; inset: 0; animation: on 1.1s .15s cubic-bezier(.2, .7, .2, 1) both; }
.light i { position: absolute; left: 50%; translate: -50%; }
.line { top: 54px; width: min(440px, 52%); height: 2px; border-radius: 2px; background: light-dark(#d4232c, #ff6a6e); box-shadow: 0 0 18px 2px var(--red); }
.glow { top: 22px; width: min(340px, 52%); height: 74px; border-radius: 50%; background: var(--red); opacity: .5; filter: blur(34px); }
.beam {
  top: 55px; width: min(860px, 100%); height: 240px; filter: blur(12px);
  background: linear-gradient(light-dark(rgba(196, 22, 31, .425), rgba(229, 56, 63, .5)), light-dark(rgba(181, 18, 27, .064), rgba(138, 10, 18, .2)) 45%, transparent 92%);
  clip-path: polygon(24% 0, 76% 0, 100% 100%, 0 100%);
}
.name { position: relative; max-width: 100%; padding: 0 12px; animation: rise .8s .35s both; }
@keyframes on { from { opacity: .2; transform: scaleX(.45); } to { opacity: 1; transform: none; } }
@keyframes rise { from { opacity: 0; translate: 0 18px; } to { opacity: 1; translate: 0 0; } }
</style>
