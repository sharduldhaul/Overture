<script setup>
// The symbols of the home places. Each has one red part, the part that says what the place is for.
defineProps({ name: { type: String, required: true } });
</script>

<template>
  <svg viewBox="0 0 48 48" aria-hidden="true">
    <template v-if="name === 'projects'"><!-- a stack of cards, the front one in use -->
      <path class="quiet" d="M15 5.5h18" />
      <path d="M10.5 12.5h27" class="half" />
      <rect x="5.5" y="19.5" width="37" height="23" rx="5" />
      <path class="red" d="M13.5 31h11" />
    </template>
    <template v-else-if="name === 'activity'"><!-- a heartbeat -->
      <path d="M3.5 26H12M36 26h8.5" />
      <path class="red" d="M12 26l5-9.5 7.5 23L31 8.5 36 26" />
    </template>
    <template v-else><!-- a clock at ten past ten, whose hands make a check mark -->
      <circle cx="24" cy="24" r="20" />
      <path class="quiet" d="M24 8.5V11M39.5 24H37M24 39.5V37M8.5 24H11" />
      <path class="red" d="M15.5 21.5l7 7.5 11-13" />
    </template>
  </svg>
</template>

<style scoped>
svg { fill: none; stroke: currentColor; stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
.quiet { opacity: .5; } .half { opacity: .75; }
.red { stroke: var(--red); stroke-width: 3.6; }
</style>
