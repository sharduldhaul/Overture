// Turns file text into safe HTML. Loaded only when a file is opened.
import DOMPurify from "dompurify";
import hljs from "highlight.js/lib/common";
import { Marked } from "marked";

const NAMES = { h: "cpp", hpp: "cpp", cc: "cpp", cxx: "cpp", mm: "objectivec", m: "objectivec", jsx: "javascript", mjs: "javascript",
  cjs: "javascript", tsx: "typescript", vue: "xml", html: "xml", svg: "xml", plist: "xml", toml: "ini", cfg: "ini", conf: "ini",
  yml: "yaml", zsh: "bash", sh: "bash", excalidraw: "json", ipynb: "json", jsonl: "json", dockerfile: "bash", metal: "cpp" };
const escape = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

export function code(text, name) {
  const ending = name.toLowerCase().split(".").pop();
  const language = NAMES[ending] || ending;
  // Colouring very long files would freeze the page.
  if (!hljs.getLanguage(language) || text.length > 200000) return escape(text);
  return hljs.highlight(text, { language, ignoreIllegals: true }).value;
}

const marked = new Marked({
  gfm: true,
  renderer: {
    code: ({ text, lang }) => `<pre><code>${code(text, (lang || "").split(/\s/)[0] || "txt")}</code></pre>`,
    // Pictures would need requests to other sites, so their description stands in.
    image: ({ text }) => `<em>Image: ${escape(text || "no description")}</em>`,
  },
});

export function markdown(text) {
  const body = text.replace(/^---\n[\s\S]*?\n---\n/, "");
  return DOMPurify.sanitize(marked.parse(body), { FORBID_TAGS: ["style", "img", "form", "video", "audio"], FORBID_ATTR: ["style", "id", "name"] });
}
