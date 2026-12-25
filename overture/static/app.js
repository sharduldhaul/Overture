"use strict";
// All text from logs is set with textContent, so nothing in a log can run as HTML.
const AGENTS = [["claude", "Claude"], ["codex", "Codex"], ["agy", "AGY"]];
const NAMES = Object.fromEntries(AGENTS);
const $ = (id) => document.getElementById(id);
const open = new Set(location.hash ? [decodeURIComponent(location.hash.slice(1))] : []); // /#Name opens a project
let state = null;
let show = "all";
try { show = localStorage.getItem("overture.show") || "all"; } catch (_) { /* storage can be off */ }

function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}
const plural = (n, one, many = one + "s") => `${n.toLocaleString()} ${n === 1 ? one : many}`;
const compact = (n) => new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(n);
const hours = (n) => `${n.toFixed(1)} h`;
const localDay = (iso) => new Date(iso + "T00:00:00");
const dayName = (iso, opts) => localDay(iso).toLocaleDateString(undefined, opts || { month: "short", day: "numeric" });

function ago(ts) {
  if (!ts) return "No activity yet";
  const s = Math.max(0, state.generated - ts);
  if (s < 90) return "Just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  const d = Math.round(s / 86400);
  if (d < 28) return d === 1 ? "1 day ago" : `${d} days ago`;
  return new Date(ts * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}
const size = (n) => (n < 15 ? "s1" : n < 80 ? "s2" : "s3");

function score(p, top) {
  const names = el("div", "names");
  for (const [id, name] of AGENTS) names.append(el("span", p.agents[id] ? "on" : "", name));
  names.append(el("span", "h", "Hours"));
  const plot = el("div", "plot");
  const dates = el("div", "dates");
  state.days.forEach((day, i) => {
    const col = el("div", "day");
    if (i && localDay(day).getDay() === 1) col.classList.add("week");
    if (i === state.days.length - 1) col.classList.add("today");
    AGENTS.forEach(([id], row) => {
      const n = p.agents[id] ? p.agents[id].activity[i] : 0;
      if (!n) return;
      const note = el("i", `note ${id} ${size(n)}`);
      note.style.top = `${row * 22 + 11}px`;
      col.append(note);
    });
    if (p.hours[i] > 0) {
      const bar = el("i", "hour");
      bar.style.height = `${Math.max(2, (p.hours[i] / top) * 30)}px`;
      col.append(bar);
    }
    col.addEventListener("pointermove", (e) => tip(e, p, i));
    col.addEventListener("pointerleave", () => { $("tip").hidden = true; });
    plot.append(col);
    if (localDay(day).getDay() === 1 && i < 26) {
      const label = el("span", "", dayName(day));
      label.style.left = `${(i / state.days.length) * 100}%`;
      dates.append(label);
    }
  });
  const node = el("div", "score", names, plot, dates);
  plot.setAttribute("role", "img");
  plot.setAttribute("aria-label", `Daily activity for ${p.name}, last 28 days. Open the project for the table.`);
  return node;
}

function tip(e, p, i) {
  const box = $("tip");
  box.replaceChildren(el("p", "", dayName(state.days[i], { weekday: "short", month: "short", day: "numeric" })));
  let any = false;
  for (const [id, name] of AGENTS) {
    const n = p.agents[id] ? p.agents[id].activity[i] : 0;
    if (!n) continue;
    any = true;
    const key = el("i");
    key.style.background = `var(--${id})`;
    box.append(el("div", "", key, el("b", "", plural(n, "step")), name));
  }
  if (p.hours[i] > 0) { any = true; box.append(el("div", "", el("b", "", hours(p.hours[i])), "tracked")); }
  if (!any) box.append(el("div", "", "Nothing recorded"));
  box.hidden = false;
  const r = box.getBoundingClientRect();
  box.style.left = `${Math.min(e.clientX + 14, innerWidth - r.width - 8)}px`;
  box.style.top = `${e.clientY + 18 + r.height > innerHeight ? e.clientY - r.height - 10 : e.clientY + 18}px`;
}

function list(title, items, none) {
  return el("section", "", el("h3", "", title),
    items.length ? el("ul", "", ...items) : el("p", "none", none));
}

function detail(p) {
  const box = el("div", "detail");
  const agents = AGENTS.filter(([id]) => p.agents[id]).map(([id, name]) => {
    const a = p.agents[id];
    const bits = [a.active ? "Working now" : ago(a.last), a.branch && `branch ${a.branch}`, a.model].filter(Boolean);
    const tokens = id === "agy" ? "Token use is not recorded by AGY"
      : `${compact(a.tokens_in)} tokens in, ${compact(a.tokens_cached)} from cache, ${compact(a.tokens_out)} out`;
    return el("li", "", el("i", `note ${id}`), name, el("small", "", bits.join(", ")), el("small", "", tokens));
  });
  box.append(list("Agents, last 28 days", agents, "No agent has worked here."));
  box.append(list("Latest sessions", p.sessions.map((s) => el("li", "",
    el("i", `note ${s.agent}`), s.prompt || "No typed prompt",
    el("small", "", [ago(s.last), plural(s.steps, "step"), s.branch].filter(Boolean).join(", ")))),
    "No sessions in the last 28 days."));
  box.append(list("Open tasks", p.tasks.slice(0, 8).map((t) => el("li", "", t.text,
    t.started || t.tags.length ? el("small", "", [t.started && "Started", ...t.tags].filter(Boolean).join(", ")) : null)),
    "No open tasks in Taskwarrior."));
  const commits = p.commits.map((c) => el("li", "", c.subject,
    el("small", "", `${ago(c.ts)}, ${c.author}, ${p.repos.length > 1 ? c.repo + " " : ""}${c.sha}`)));
  const git = list("Latest commits", commits, "No git repository linked.");
  for (const r of p.repos) {
    git.append(el("p", "src", `${r.name}: on ${r.branch}, ${r.uncommitted ? plural(r.uncommitted, "uncommitted file") : "nothing uncommitted"}`));
  }
  box.append(git);

  const table = el("table", "", el("thead", "", el("tr", "", ...["Day", "Claude", "Codex", "AGY", "Hours"].map((h) => {
    const th = el("th", "", h); th.scope = "col"; return th;
  }))));
  const body = el("tbody");
  state.days.forEach((d, i) => {
    const steps = AGENTS.map(([id]) => (p.agents[id] ? p.agents[id].activity[i] : 0));
    if (!steps.some(Boolean) && !p.hours[i]) return;
    body.prepend(el("tr", "", el("td", "", dayName(d)), ...steps.map((n) => el("td", "", String(n))),
      el("td", "", p.hours[i].toFixed(1))));
  });
  table.append(body);
  box.append(el("details", "wide", el("summary", "", "Daily figures as a table"), table));
  return box;
}

function project(p, top) {
  const toggle = el("button", "", p.name);
  toggle.type = "button";
  toggle.dataset.project = p.name;
  toggle.setAttribute("aria-expanded", String(open.has(p.name)));
  const about = el("div", "", el("h2", "", toggle),
    p.objective ? el("p", "objective", p.objective) : null,
    el("p", "next", el("b", "", "Next: "), p.next ? p.next.text : "not set",
      p.next ? el("span", "src", ` (${p.next.source})`) : null),
    p.blockers ? el("p", "blocked", el("b", "", "Blocked: "), p.blockers) : null);
  const live = AGENTS.filter(([id]) => p.agents[id] && p.agents[id].active).map(([, n]) => n);
  const facts = el("div", "facts", el("strong", "", hours(p.hours_week)), el("span", "", "this week"),
    el("span", "when", live.length ? `${live.join(", ")} working now` : ago(p.last)),
    el("span", "", plural(p.tasks.length, "open task")),
    p.running ? el("span", "", "Timer running") : null);
  const node = el("article", "project", el("div", "system", about, score(p, top), facts));
  if (open.has(p.name)) node.append(detail(p));
  toggle.addEventListener("click", () => {
    if (open.has(p.name)) open.delete(p.name); else open.add(p.name);
    render();
  });
  return node;
}

function render() {
  const focused = document.activeElement && document.activeElement.dataset.project;
  const week = state.generated - 7 * 86400;
  const worked = (p) => (p.last || 0) > week || p.hours.slice(-7).some((h) => h > 0);
  const sorted = [...state.projects].sort((a, b) => (b.last || 0) - (a.last || 0));
  const visible = show === "recent" ? sorted.filter(worked) : sorted;
  const top = Math.max(1, ...state.projects.flatMap((p) => p.hours));
  $("tip").hidden = true;
  $("controls").hidden = false;
  document.querySelectorAll("[data-show]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.show === show)));
  $("summary").textContent = `${state.demo ? "Demo with made-up projects. " : ""}` +
    `${state.projects.filter(worked).length} of ${plural(state.projects.length, "project")} active in the last 7 days, ` +
    `${hours(state.hours_week)} tracked on them this week. Updated ${new Date(state.generated * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}.`;
  $("warnings").hidden = !state.warnings.length;
  $("warnings").replaceChildren(...state.warnings.map((w) => el("li", "", w)));
  $("projects").replaceChildren(...(visible.length ? visible.map((p) => project(p, top))
    : [el("p", "empty", state.projects.length ? "No project activity in the last 7 days. Choose All projects to see the rest."
      : "No projects yet. Add them to ~/.config/overture/config.json.")]));
  const box = $("unassigned");
  box.hidden = !state.unassigned.length;
  if (state.unassigned.length) {
    const rows = state.unassigned.slice(0, 12).map((u) => el("li", "", el("span", "", u.path),
      el("span", "", `${Object.keys(u.agents).map((a) => NAMES[a]).join(", ")}, ${ago(u.last)}`)));
    const rest = state.unassigned.length - rows.length;
    box.replaceChildren(el("h2", "", "Folders without a project"),
      el("p", "", "Agents worked here in the last 28 days. Add a folder to a project's paths to count it."),
      el("ul", "", ...rows), rest > 0 ? el("p", "", `and ${rest} more`) : "");
  }
  if (focused) {
    const again = [...document.querySelectorAll("[data-project]")].find((b) => b.dataset.project === focused);
    if (again) again.focus({ preventScroll: true });
  }
}

async function load() {
  try {
    const response = await fetch("/api/state");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    state = data;
    render();
  } catch (error) {
    $("summary").textContent = `Could not refresh: ${error.message}. ` +
      (state ? "Showing the last figures." : "Check that Overture is still running, then reload.");
  }
}
document.querySelectorAll("[data-show]").forEach((b) => b.addEventListener("click", () => {
  show = b.dataset.show;
  try { localStorage.setItem("overture.show", show); } catch (_) { /* storage can be off */ }
  render();
}));
load();
setInterval(() => { if (!document.hidden) load(); }, 60000);
document.addEventListener("visibilitychange", () => { if (!document.hidden && state) load(); });
