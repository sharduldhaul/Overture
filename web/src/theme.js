import { watch } from "vue";
import { remembered } from "./store.js";

/** "dark" or "light", remembered in this browser. public/theme.js applies it before the first paint. */
export const theme = remembered("theme", "dark");

/** The colour for the current theme, for canvases. Styles use light-dark() instead. */
export const pick = (light, dark) => (theme.value === "light" ? light : dark);

const apply = () => { document.documentElement.dataset.theme = theme.value; };
apply();
watch(theme, () => {
  if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) document.startViewTransition(apply).finished.catch(() => {});
  else apply();
});
