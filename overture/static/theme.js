// Runs before the first paint, so a light page never flashes dark.
try {
  const choice = localStorage.getItem("overture.theme");
  if (choice === '"light"' || (choice === '"system"' && matchMedia("(prefers-color-scheme: light)").matches)) document.documentElement.dataset.theme = "light";
} catch { /* storage can be off */ }
