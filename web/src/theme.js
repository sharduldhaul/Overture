import { computed, ref, watch } from "vue";
import { remembered } from "./store.js";

const system = matchMedia("(prefers-color-scheme: light)");
const systemLight = ref(system.matches);
system.addEventListener("change", (event) => { systemLight.value = event.matches; });

/** "light", "dark" or "system", remembered in this browser. public/theme.js applies it before the first paint. */
export const choice = remembered("theme", "dark");

/** The theme on screen now: "light" or "dark". */
export const theme = computed(() => (choice.value === "system" ? (systemLight.value ? "light" : "dark") : choice.value));

/** The colour for the current theme, for canvases. Styles use light-dark() instead. */
export const pick = (light, dark) => (theme.value === "light" ? light : dark);

const apply = () => { document.documentElement.dataset.theme = theme.value; };
apply();
watch(theme, () => {
  if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) document.startViewTransition(apply).finished.catch(() => {});
  else apply();
});
