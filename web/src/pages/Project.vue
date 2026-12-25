<script setup>
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import ProjectCalendar from "../charts/ProjectCalendar.vue";
import DiagramGallery from "../components/DiagramGallery.vue";
import HoverButton from "../components/HoverButton.vue";
import Lamp from "../components/Lamp.vue";
import ProjectFiles from "../components/ProjectFiles.vue";
import RippleButton from "../components/RippleButton.vue";
import ScrewText from "../components/ScrewText.vue";
import Sparkles from "../components/Sparkles.vue";
import TaskStack from "../components/TaskStack.vue";
import { play } from "../sound.js";
import { AGENTS, ago, plural, projects, store } from "../store.js";

const props = defineProps({ name: { type: String, required: true } });
const project = computed(() => projects.value.find((p) => p.name === props.name));
const latest = computed(() => project.value.sessions.find((s) => s.resume));
const tasks = computed(() => project.value.tasks.map((t) => ({
  title: t.text, note: t.tags.join(", "), meta: t.started ? "Started" : "", lit: t.started,
})));

const TABS = ["Timeline", "Tasks", "Sessions", "Files", "Design"];
// The tab is part of the address, so going back from a diagram returns to it.
const route = useRoute();
const router = useRouter();
const tab = computed(() => TABS.find((t) => t.toLowerCase() === route.query.tab) ?? "Timeline");
function choose(name) {
  if (tab.value === name) return;
  router.replace({ query: { tab: name.toLowerCase() } });
  play("press");
}

const message = ref("");
let timer = 0;
async function copy(session) {
  try {
    await navigator.clipboard.writeText(session.resume);
    message.value = "Copied. Paste it in a terminal to continue.";
    play("done");
  } catch {
    message.value = `Could not copy. The command is: ${session.resume}`;
    play("error");
    return;
  }
  clearTimeout(timer);
  timer = setTimeout(() => { message.value = ""; }, 4000);
}
</script>

<template>
  <div v-if="project">
    <component :is="project.effect === 'lamp' ? Lamp : Sparkles" :class="project.effect"><ScrewText as="h1" :text="project.name" /></component>
    <div class="body">
      <section class="now">
        <p v-if="project.objective" class="soft">{{ project.objective }}</p>
        <h2><span class="soft">Next</span> {{ project.next ? project.next.text : "Not set yet" }}</h2>
        <p v-if="project.blockers" class="blocked">Blocked: {{ project.blockers }}</p>
        <HoverButton v-if="latest" :text="`Copy ${AGENTS[latest.agent]} resume command`" @click="copy(latest)" />
        <p class="tip-line" role="status">{{ message }}</p>
      </section>

      <div class="switch" role="group" aria-label="Project details">
        <RippleButton v-for="name in TABS" :key="name" :active="tab === name" @click="choose(name)">{{ name }}</RippleButton>
      </div>

      <section :aria-label="tab" class="panel" :class="{ wide: tab === 'Files' || tab === 'Design' }">
        <ProjectCalendar v-if="tab === 'Timeline'" :key="project.name" :project="project" :days="store.data.days" />

        <template v-else-if="tab === 'Tasks'">
          <TaskStack v-if="tasks.length" :items="tasks" label="Open tasks" class="narrow" />
          <p v-else class="empty">No open tasks in Taskwarrior.</p>
        </template>

        <template v-else-if="tab === 'Sessions'">
          <ul v-if="project.sessions.length" class="rows narrow">
            <li v-for="(s, i) in project.sessions" :key="i">
              <div>
                <p class="prompt">{{ s.prompt || "No typed prompt" }}</p>
                <p class="soft small">{{ [AGENTS[s.agent], ago(s.last), plural(s.steps, "step"), s.branch].filter(Boolean).join(", ") }}</p>
              </div>
              <button v-if="s.resume" type="button" class="copy" :aria-label="`Copy the command to resume this ${AGENTS[s.agent]} session`" @click="copy(s)">Copy</button>
            </li>
          </ul>
          <p v-else class="empty">No sessions in the last 28 days.</p>
        </template>

        <ProjectFiles v-else-if="tab === 'Files'" :project="project" />
        <DiagramGallery v-else :key="project.name" :name="project.name" />
      </section>
    </div>
  </div>
  <div v-else class="page missing">
    <h1>No project called “{{ name }}”</h1>
    <p><RouterLink to="/projects">See all projects</RouterLink></p>
  </div>
</template>

<style scoped>
h1 { font-size: clamp(40px, 8vw, 88px); line-height: 1.02; letter-spacing: -.05em; text-align: center; overflow-wrap: anywhere; }
.sparkles { padding-top: 84px; }
.body { max-width: 1000px; margin: 0 auto; padding: 8px 24px 150px; position: relative; }
.now { text-align: center; display: grid; justify-items: center; gap: 14px; }
h2 { font-size: clamp(22px, 3.4vw, 32px); line-height: 1.25; max-width: 26ch; margin: 10px 0 6px; overflow-wrap: anywhere; }
.blocked { color: var(--red); }
.now .tip-line { max-width: 100%; overflow-wrap: anywhere; }
.switch { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; margin: 34px 0 40px; }
.panel { min-height: 260px; }
.wide { width: min(1240px, 100vw - 48px); margin-left: 50%; translate: -50%; }
.panel .empty { text-align: center; }
.narrow { max-width: 640px; margin: 0 auto; }
.rows li { display: flex; justify-content: space-between; align-items: baseline; gap: 22px; padding: 13px 0; border-bottom: 1px solid var(--line); }
.rows li > div { min-width: 0; }
.prompt { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.small { font-size: 13.5px; } .rows .small { flex: none; } .rows div .small { margin-top: 3px; }
.copy { flex: none; color: var(--soft); padding: 5px 14px; border: 1px solid var(--line); border-radius: 99px; font-size: 14px; transition: .2s; }
.copy:hover { color: var(--ink); border-color: var(--red); }
.missing { min-height: 80dvh; display: grid; place-content: center; text-align: center; gap: 18px; }
.missing h1 { font-size: 34px; } .missing a { border-bottom: 1px solid var(--red); }
@media (max-width: 640px) { .body { padding: 8px 10px 160px; } .switch { gap: 0; } .wide { width: calc(100vw - 20px); } }
</style>
