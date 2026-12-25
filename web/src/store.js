import { computed, reactive, ref, watch } from "vue";

export const AGENTS = { claude: "Claude", codex: "Codex", agy: "AGY" };

export const store = reactive({ data: null, error: "" });

/** A value remembered in this browser. */
export function remembered(key, fallback) {
  let first = fallback;
  try {
    first = JSON.parse(localStorage.getItem(`overture.${key}`)) ?? fallback;
  } catch { /* storage can be off */ }
  const value = ref(first);
  watch(value, (v) => {
    try {
      localStorage.setItem(`overture.${key}`, JSON.stringify(v));
    } catch { /* storage can be off */ }
  });
  return value;
}

export const focus = remembered("focus", true);
export const view = remembered("view", "deck");
export const sound = remembered("sound", true);

export async function refresh() {
  try {
    const response = await fetch("/api/state");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    store.data = data;
    store.error = "";
  } catch (error) {
    store.error = store.data
      ? `Could not refresh (${error.message}). These are the last figures.`
      : "Could not load your projects. Check that Overture is still running, then reload.";
  }
}

export function start() {
  refresh();
  setInterval(() => { if (!document.hidden) refresh(); }, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
}

/** Most recently worked on first. */
export const projects = computed(() =>
  [...(store.data?.projects ?? [])].sort((a, b) => (b.last || 0) - (a.last || 0)));

export const activeCount = computed(() =>
  projects.value.filter((p) => (p.last || 0) > store.data.generated - 7 * 86400 || p.hours.slice(-7).some(Boolean)).length);

export const plural = (n, one, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
export const compact = (n) => new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(n);
export const hours = (n) => (n > 0 && n < 0.05 ? "<0.1 h" : `${n.toFixed(1)} h`);
export const day = (iso, options = { month: "short", day: "numeric" }) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, options);

export function ago(ts) {
  if (!ts) return "No activity yet";
  const s = Math.max(0, store.data.generated - ts);
  if (s < 90) return "Just now";
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  const d = Math.round(s / 86400);
  if (d < 28) return `${plural(d, "day")} ago`;
  return new Date(ts * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}
