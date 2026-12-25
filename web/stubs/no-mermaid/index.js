// Stands in for Mermaid, which would add megabytes and old dependencies.
// `npx excalidraw mermaid <file>` does the same conversion (see ADR 9).
export async function parseMermaidToExcalidraw() {
  throw new Error("Mermaid is not included. Convert the file with `npx excalidraw mermaid`, then open the result.");
}
