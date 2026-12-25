import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [vue()],
  build: { outDir: "../overture/static", emptyOutDir: true },
  // During development, data comes from a running `python3 -m overture`.
  server: { proxy: { "/api": { target: process.env.OVERTURE_API || "http://localhost:4664", changeOrigin: true } } },
});
