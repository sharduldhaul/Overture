// The Excalidraw editor, which is a React component. Loaded only when a diagram is opened.
import { Excalidraw, MainMenu, hashElementsVersion, serializeAsJSON } from "@excalidraw/excalidraw";
import "@excalidraw/excalidraw/index.css";
import { createElement as h } from "react";
import { theme } from "./theme.js";
import { createRoot } from "react-dom/client";

const { DefaultItems } = MainMenu;

/** Show `scene` in `element`. Calls onEdit(readText) after each change the person makes. */
export function openEditor(element, { scene, name, onEdit }) {
  const root = createRoot(element);
  let touched = false;
  let last = null;
  const touch = () => { touched = true; };
  // Loading a file also triggers changes; only those after a click or key press count.
  for (const type of ["pointerdown", "keydown", "drop", "paste"]) element.addEventListener(type, touch, true);

  root.render(h(Excalidraw, {
    initialData: { elements: scene.elements, files: scene.files, appState: { ...scene.appState, collaborators: undefined } },
    // Start with the whole diagram in view.
    excalidrawAPI(api) {
      if (scene.elements.length) setTimeout(() => api.scrollToContent(undefined, { fitToContent: true }), 60);
    },
    name, theme: theme.value, autoFocus: true, aiEnabled: false,
    UIOptions: { canvasActions: { loadScene: false, saveToActiveFile: false, export: false, toggleTheme: false } },
    onChange(elements, appState, files) {
      const mark = `${hashElementsVersion(elements)} ${appState.viewBackgroundColor} ${Object.keys(files).length}`;
      if (mark === last) return;
      const first = last === null;
      last = mark;
      if (touched && !first) onEdit(() => serializeAsJSON(elements, appState, files, "local"));
    },
  }, h(MainMenu, null, h(DefaultItems.SaveAsImage), h(DefaultItems.SearchMenu), h(DefaultItems.Help), h(DefaultItems.ClearCanvas),
    h(MainMenu.Separator), h(DefaultItems.ChangeCanvasBackground))));
  return () => root.unmount();
}
