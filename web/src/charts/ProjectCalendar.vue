<script setup>
// The last four weeks as a calendar. Choosing a day springs open what happened on it.
// After Inspira UI's Spring Calendar (MIT, see INSPIRA-UI-LICENSE); D3 draws the marks.
import * as d3 from "d3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { reducedMotion } from "../motion.js";
import { play } from "../sound.js";
import { AGENTS, day, hours, plural } from "../store.js";

const props = defineProps({ project: { type: Object, required: true }, days: { type: Array, required: true } });
const SHOWN = 4;
const grid = ref(null);
const inside = ref(null);
const height = ref("auto");

const agents = computed(() => Object.keys(AGENTS).filter((id) => props.project.agents[id]));
const steps = (i) => d3.sum(agents.value, (id) => props.project.agents[id].activity[i]);
const busy = computed(() => props.days.map((_, i) => steps(i) > 0 || props.project.hours[i] > 0 || props.project.diary[i].commits.length > 0));
const chosen = ref(Math.max(0, busy.value.lastIndexOf(true)) || props.days.length - 1);
const unit = computed(() => [0.5, 1, 2].find((u) => (d3.max(props.project.hours) || 0) / u <= 10) ?? 4);
const long = (i) => day(props.days[i], { weekday: "long", month: "short", day: "numeric" });
const summary = (i) => [props.project.hours[i] > 0 && `${hours(props.project.hours[i])} tracked`, steps(i) && plural(steps(i), "agent step"),
  props.project.diary[i].commits.length && plural(props.project.diary[i].commits.length, "commit")].filter(Boolean).join(", ");

const groups = computed(() => {
  const i = chosen.value;
  const { work, prompts, commits } = props.project.diary[i];
  const all = [
    { name: "Tracked", items: Object.entries(work).sort((a, b) => b[1] - a[1]).map(([title, h]) => ({ title, side: hours(h) })) },
    { name: "Agents", items: agents.value.filter((id) => props.project.agents[id].activity[i])
      .map((id) => ({ title: AGENTS[id], note: prompts[id], side: plural(props.project.agents[id].activity[i], "step") })) },
    { name: "Commits", items: commits.map((title) => ({ title })) },
  ].filter((g) => g.items.length);
  let n = 0;
  return all.map((g) => ({ ...g, more: g.items.length - SHOWN, items: g.items.slice(0, SHOWN).map((x) => ({ ...x, n: n++ })) }));
});

function draw() {
  const size = d3.scaleSqrt([0, d3.max(props.days, (_, i) => steps(i)) || 1], [2.2, 8]);
  const cells = d3.select(grid.value).selectAll("svg").data(props.days.map((_, i) => i));
  cells.attr("viewBox", "0 0 48 22").selectAll(".agent").data((i) => (steps(i) ? [i] : [])).join((enter) => enter.append("circle").attr("class", "agent").attr("r", 0))
    .attr("cx", 9).attr("cy", 12).attr("fill", "var(--red)")
    .transition().duration(reducedMotion() ? 0 : 420).delay((i) => (reducedMotion() ? 0 : i * 9)).ease(d3.easeCubicOut).attr("r", (i) => size(steps(i)));
  cells.selectAll(".hour").data((i) => {
    const h = props.project.hours[i];
    return d3.range(h > 0 ? Math.min(10, Math.max(1, Math.round(h / unit.value))) : 0);
  }).join("circle").attr("class", "hour").attr("r", 1.7).attr("fill", "light-dark(#7e5956, #d9cbc8)")
    .attr("cx", (k) => 23 + (k % 5) * 5.3).attr("cy", (k) => 15 - Math.floor(k / 5) * 5.6);
}

function choose(i, focus) {
  if (i < 0 || i >= props.days.length) return;
  if (i !== chosen.value) play("press");
  chosen.value = i;
  if (focus) grid.value.querySelectorAll("button")[i].focus();
}
function key(event) {
  const move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[event.key];
  if (!move) return;
  event.preventDefault();
  choose(chosen.value + move, true);
}

let observer;
onMounted(() => {
  draw();
  observer = new ResizeObserver(() => { height.value = `${inside.value.offsetHeight}px`; });
  observer.observe(inside.value);
});
onBeforeUnmount(() => observer.disconnect());
watch(() => props.project, draw, { flush: "post" });
</script>

<template>
  <div class="calendar">
    <div>
      <div ref="grid" class="days" role="group" aria-label="Last 28 days" @keydown="key">
        <button v-for="(d, i) in days" :key="d" type="button" :class="{ on: i === chosen, idle: !busy[i] }" :aria-pressed="i === chosen" :tabindex="i === chosen ? 0 : -1"
          :aria-label="`${long(i)}: ${summary(i) || 'nothing recorded'}`" @click="choose(i)">
          <small>{{ day(d, { weekday: "short" }) }}</small>
          <strong>{{ i === 0 || d.endsWith("-01") ? day(d) : Number(d.slice(8)) }}</strong>
          <svg aria-hidden="true" />
        </button>
      </div>
      <p class="tip-line">The red dot grows with agent steps. Each pale dot is {{ hours(unit) }} tracked.</p>
    </div>
    <section class="detail" :style="{ height }" aria-live="polite">
      <div ref="inside" class="inside">
        <h3><Transition name="morph"><span :key="chosen">{{ long(chosen) }}</span></Transition></h3>
        <div :key="chosen" class="groups">
          <p class="soft">{{ summary(chosen) || "Nothing recorded." }}</p>
          <div v-for="g in groups" :key="g.name">
            <h4>{{ g.name }}</h4>
            <ul>
              <li v-for="x in g.items" :key="x.n" :style="{ '--n': x.n }"><span class="title">{{ x.title }}</span><span v-if="x.side" class="soft num">{{ x.side }}</span><span v-if="x.note" class="soft note">{{ x.note }}</span></li>
            </ul>
            <p v-if="g.more > 0" class="soft more">and {{ g.more }} more</p>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.calendar { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: 36px; align-items: start; }
.days { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 8px; }
.days button { display: grid; justify-items: center; padding: 9px 4px 8px; border: 1px solid var(--line); border-radius: 16px; background: light-dark(rgba(246, 234, 232, .72), rgba(8, 4, 5, .6)); transition: scale .45s var(--spring), background .25s, border-color .25s; }
.days button:hover { scale: 1.07; } .days button:active { scale: .92; transition-duration: .1s; } .days button:focus-visible { border-radius: 16px; }
.days small { font-size: 11.5px; color: var(--soft); } .days strong { font-weight: 500; font-size: 16px; line-height: 1.35; white-space: nowrap; letter-spacing: -.03em; }
.days svg { width: min(48px, 100%); height: 22px; }
.days .idle { opacity: .55; } .days .on { opacity: 1; background: light-dark(rgba(181, 18, 27, .16), rgba(138, 10, 18, .5)); border-color: light-dark(rgba(196, 22, 31, .51), rgba(229, 56, 63, .6)); } .on small { color: light-dark(#684441, #d8c4c1); }
.tip-line { margin-top: 14px; }
.detail { overflow: hidden; border: 1px solid var(--line); border-radius: 26px; background: light-dark(rgba(246, 234, 232, .8), rgba(5, 3, 4, .72)); transition: height .5s cubic-bezier(.3, .8, .3, 1); box-sizing: content-box; }
.inside { padding: 22px 24px 24px; }
h3 { display: grid; font-size: 24px; margin-bottom: 4px; } h3 span { grid-area: 1 / 1; }
.morph-enter-active, .morph-leave-active { transition: filter .4s, opacity .4s; } .morph-enter-from, .morph-leave-to { filter: blur(11px); opacity: 0; }
h4 { font-size: 13px; font-weight: 400; color: var(--soft); margin: 18px 0 2px; }
li { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0 14px; padding: 9px 0; border-bottom: 1px solid var(--line); animation: slide .6s var(--spring) backwards; animation-delay: calc(var(--n) * 38ms); }
li:last-child { border-bottom: 0; }
.title { overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; } .num { font-size: 13px; padding-top: 2px; }
.note { grid-column: 1 / -1; font-size: 13.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .more { font-size: 13.5px; }
@keyframes slide { from { opacity: 0; transform: translateX(14px); } }
@media (max-width: 860px) { .calendar { grid-template-columns: minmax(0, 1fr); gap: 20px; } }
@media (max-width: 480px) { .days { gap: 5px; } .days button { border-radius: 12px; padding: 7px 1px 6px; } .days strong { font-size: 13.5px; } }
</style>
