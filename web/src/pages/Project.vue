<script setup>
import { computed, ref } from "vue";
import Drawing from "../charts/Drawing.vue";
import ProjectTimeline from "../charts/ProjectTimeline.vue";
import HoverButton from "../components/HoverButton.vue";
import Lamp from "../components/Lamp.vue";
import RippleButton from "../components/RippleButton.vue";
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
const tab = ref("Timeline");
function choose(name) {
  if (tab.value === name) return;
  tab.value = name;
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
    <component :is="project.effect === 'lamp' ? Lamp : Sparkles" :class="project.effect"><h1>{{ project.name }}</h1></component>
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

      <section :aria-label="tab" class="panel">
        <ProjectTimeline v-if="tab === 'Timeline'" :project="project" :days="store.data.days" />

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

        <div v-else-if="tab === 'Files'" class="files">
          <p v-if="!project.repos.length" class="empty">No git repository linked.</p>
          <template v-else>
            <p v-for="r in project.repos" :key="r.name" class="soft branch">
              {{ r.name }} is on <span class="num">{{ r.branch }}</span> with {{ r.uncommitted ? plural(r.uncommitted, "uncommitted file") : "nothing uncommitted" }}.
            </p>
            <div>
              <h3>Recent files</h3>
              <ul class="rows">
                <li v-for="f in project.files" :key="f.repo + f.path"><span class="num path">{{ f.path }}</span><span class="small" :class="f.ts ? 'soft' : 'changed'">{{ f.ts ? ago(f.ts) : "Uncommitted" }}</span></li>
              </ul>
            </div>
            <div>
              <h3>Commits</h3>
              <ul class="rows">
                <li v-for="c in project.commits" :key="c.repo + c.sha"><span class="path">{{ c.subject }}</span><span class="soft small">{{ ago(c.ts) }}</span></li>
              </ul>
            </div>
          </template>
        </div>

        <template v-else>
          <Drawing v-if="project.hld" :name="project.name" />
          <p v-else class="empty">No drawing yet. Save one as hld.excalidraw, hld.svg or hld.png in this project's doc/arch folder.</p>
        </template>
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
.panel .empty { text-align: center; }
.narrow { max-width: 640px; margin: 0 auto; }
.rows li { display: flex; justify-content: space-between; align-items: baseline; gap: 22px; padding: 13px 0; border-bottom: 1px solid var(--line); }
.rows li > div { min-width: 0; }
.prompt { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.small { font-size: 13.5px; } .rows .small { flex: none; } .rows div .small { margin-top: 3px; }
.copy { flex: none; color: var(--soft); padding: 5px 14px; border: 1px solid var(--line); border-radius: 99px; font-size: 14px; transition: .2s; }
.copy:hover { color: var(--ink); border-color: var(--red); }
.files { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 24px 48px; }
.branch { grid-column: 1 / -1; text-align: center; }
h3 { font-size: 16px; margin-bottom: 4px; }
.path { overflow-wrap: anywhere; min-width: 0; } .num.path { font-size: 13.5px; }
.changed { color: var(--red); }
.missing { min-height: 80dvh; display: grid; place-content: center; text-align: center; gap: 18px; }
.missing h1 { font-size: 34px; } .missing a { border-bottom: 1px solid var(--red); }
@media (max-width: 640px) { .body { padding: 8px 10px 160px; } .switch { gap: 0; } }
</style>
