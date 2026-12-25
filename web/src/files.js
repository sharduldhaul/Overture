/** Requests about one project's files, diagrams and uploads. */
const query = (project, file) => new URLSearchParams(file ? { project, root: file.root, path: file.path } : { project });

async function ask(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Overture is not answering. Check that it is still running.");
  }
  if (response.ok) return response;
  const { error } = await response.json().catch(() => ({}));
  throw Object.assign(new Error(error || "Something went wrong."), { code: response.status });
}
const version = (response) => response.headers.get("ETag");

export const getTree = async (project) => (await ask(`/api/files?${query(project)}`)).json();
export const getFile = async (project, file) => (await ask(`/api/file?${query(project, file)}`)).json();
export const getDiagrams = async (project) => (await ask(`/api/diagrams?${query(project)}`)).json();

/** { image: Blob } or { scene, version } */
export async function getDiagram(project, file) {
  const response = await ask(`/api/diagram?${query(project, file)}`);
  if (response.headers.get("Content-Type").startsWith("image/")) return { image: await response.blob() };
  return { scene: await response.json(), version: version(response) };
}

/** Save a diagram and return its new version. Without `replaces`, it has to be a new file. */
export async function putDiagram(project, file, body, replaces) {
  const response = await ask(`/api/diagram?${query(project, file)}`, {
    method: "PUT", body,
    headers: { "Content-Type": "application/json", ...(replaces ? { "If-Match": replaces } : { "If-None-Match": "*" }) },
  });
  return version(response);
}

/** Add a new file to a folder. Refused with code 409 if the name is taken. */
export const putFile = (project, file, body, onProgress = () => {}) => new Promise((resolve, reject) => {
  const request = new XMLHttpRequest(); // fetch() cannot tell how much has been sent
  request.open("PUT", `/api/upload?${query(project, file)}`);
  request.setRequestHeader("Content-Type", "application/octet-stream");
  request.responseType = "json";
  request.upload.onprogress = (event) => onProgress(event.loaded);
  request.onerror = () => reject(new Error("Overture is not answering. Check that it is still running."));
  request.onload = () => {
    if (request.status < 300) resolve();
    else reject(Object.assign(new Error(request.response?.error || "Something went wrong."), { code: request.status }));
  };
  request.send(body);
});
export const UPLOAD_LIMIT = 200e6; // the same as UPLOAD_BYTES in files.py
export const isPicture = (name) => /\.(svg|png|jpe?g|gif|webp)$/i.test(name);

export const EMPTY_SCENE = JSON.stringify({
  type: "excalidraw", version: 2, source: "overture", elements: [], appState: { viewBackgroundColor: "#ffffff" }, files: {},
}, null, 2);

export function bytes(n) {
  if (n < 1000) return `${n} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let i = -1;
  do { n /= 1000; i += 1; } while (n >= 999.5 && i < units.length - 1);
  return `${n < 10 ? n.toFixed(1) : Math.round(n)} ${units[i]}`;
}
