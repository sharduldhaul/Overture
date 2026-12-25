// Runs before the first paint, so a light page never flashes dark.
try {
  if (localStorage.getItem("overture.theme") === '"light"') document.documentElement.dataset.theme = "light";
} catch { /* storage can be off */ }
