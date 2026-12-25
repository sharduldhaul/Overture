import { animate } from "../motion.js";

const VERTEX = "attribute vec2 p; varying vec2 vUv; void main(){ vUv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }";

/**
 * Fill a canvas with a fragment shader that receives vUv, u_time (seconds) and u_ratio.
 * `scale` lowers the resolution. Returns a stop function, or null when WebGL is missing.
 */
export function startShader(canvas, fragment, { scale = 1, fps = 30 } = {}) {
  const gl = canvas.getContext("webgl", { alpha: false, antialias: false, powerPreference: "low-power" });
  if (!gl) return null;
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, `precision highp float;\n${fragment}`]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const position = gl.getAttribLocation(program, "p");
  gl.enableVertexAttribArray(position);
  gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
  const time = gl.getUniformLocation(program, "u_time");
  const ratio = gl.getUniformLocation(program, "u_ratio");

  let now = 20;
  const draw = (t = now) => {
    now = t;
    gl.uniform1f(time, t);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  };
  const observer = new ResizeObserver(() => {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    canvas.width = Math.max(1, Math.round(w * scale));
    canvas.height = Math.max(1, Math.round(h * scale));
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform1f(ratio, w / h);
    draw();
  });
  observer.observe(canvas);
  const stop = animate(draw, fps);
  return () => {
    stop();
    observer.disconnect();
    gl.getExtension("WEBGL_lose_context")?.loseContext();
  };
}
