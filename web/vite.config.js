import { createReadStream, existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

const FONTS = "node_modules/@excalidraw/excalidraw/dist/prod/fonts";
const API = process.env.OVERTURE_API || "http://localhost:4664";

/** Serve Excalidraw's fonts from Overture itself. Xiaolai (Chinese, 13 MB) is left out. */
const excalidrawFonts = {
  name: "excalidraw-fonts",
  generateBundle() {
    for (const family of readdirSync(FONTS).filter((f) => f !== "Xiaolai")) {
      for (const file of readdirSync(join(FONTS, family)).filter((f) => f.endsWith(".woff2"))) {
        this.emitFile({ type: "asset", fileName: `fonts/${family}/${file}`, source: readFileSync(join(FONTS, family, file)) });
      }
    }
  },
  /** Also forget where Xiaolai is, and never fall back to a font server on the internet. */
  transform(code, id) {
    if (!id.includes("@excalidraw/excalidraw") || !code.includes("./fonts/Xiaolai/")) return null;
    const names = new Set([...code.matchAll(/([\w$]+)="\.\/fonts\/Xiaolai\/[^"]+"/g)].map((m) => m[1]));
    const kept = code.replace(/\{uri:([\w$]+),descriptors:\{unicodeRange:"[^"]*"\}\},?/g, (all, name) => (names.has(name) ? "" : all));
    const local = kept.replace("`https://esm.sh/${", "`${location.origin}/${");
    if (kept === code || local === kept) this.error("Excalidraw's font list has changed; check excalidrawFonts.");
    return { code: local, map: null };
  },
  configureServer(server) {
    server.middlewares.use("/fonts", (request, response, next) => {
      const path = join(FONTS, request.url.split("?")[0]);
      if (existsSync(path)) createReadStream(path).pipe(response);
      else next();
    });
  },
};

/** The editor is in English, so its other languages are left out. */
const englishOnly = {
  name: "excalidraw-english-only",
  enforce: "pre",
  resolveId: (id, from) => (/\/locales\/(?!en)[\w-]+\.js$/.test(id) && from?.includes("@excalidraw") ? "\0no-locale" : null),
  load: (id) => (id === "\0no-locale" ? "export default {}" : null),
};

/** Excalidraw's package carries the public key of its own collaboration server. Overture has no use for it. */
const noCollabKey = {
  name: "excalidraw-no-collab-key",
  transform(code, id) {
    if (!id.includes("@excalidraw/excalidraw") || !code.includes("VITE_APP_FIREBASE_CONFIG:")) return null;
    return { code: code.replace(/VITE_APP_FIREBASE_CONFIG:(['"`])\{.*?\}\1/g, "VITE_APP_FIREBASE_CONFIG:$1{}$1"), map: null };
  },
  generateBundle(options, bundle) {
    for (const file of Object.values(bundle)) {
      if (/AIza[\w-]{35}/.test(file.code ?? "")) this.error(`${file.fileName} contains a Google API key.`);
    }
  },
};

export default defineConfig({
  plugins: [englishOnly, vue(), excalidrawFonts, noCollabKey],
  resolve: { alias: { "@excalidraw/mermaid-to-excalidraw": join(import.meta.dirname, "stubs/no-mermaid/index.js") } },
  define: { "process.env.IS_PREACT": JSON.stringify("false") },
  build: { outDir: "../overture/static", emptyOutDir: true, chunkSizeWarningLimit: 3000 },
  // During development, data comes from a running `python3 -m overture`, which only accepts saves from its own address.
  server: { proxy: { "/api": { target: API, changeOrigin: true, headers: { origin: API } } } },
});
