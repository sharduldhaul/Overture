import { sound } from "./store.js";

// Every sound is made here from a few short tones, so there are no audio files.
// Browsers allow audio only after a click or key press; hovering is silent until then.
let audio = null;
let lastHover = 0;
const LOUDNESS = 3; // laptop speakers need this; the volumes below are relative
let clock = { at: 0, time: -1 };

/** Audio can stop for good while a tab stays open: Safari interrupts it, or the Mac sleeps. */
function stuck() {
  if (audio.state === "closed") return true;
  if (audio.state !== "running") return false;
  const now = performance.now();
  if (now - clock.at < 500) return false;
  const frozen = audio.currentTime === clock.time;
  clock = { at: now, time: audio.currentTime };
  return frozen;
}

// Each click or key press starts the audio, or brings it back.
export function wake() {
  if (!sound.value) return;
  if (audio && stuck()) {
    if (audio.state !== "closed") audio.close().catch(() => {});
    audio = null;
  }
  if (!audio) {
    audio = new AudioContext();
    clock = { at: performance.now(), time: -1 };
  }
  if (audio.state === "running") return;
  const waiting = audio;
  waiting.resume().catch(() => {});
  // One that will not restart is dropped, so the next click makes a new one.
  setTimeout(() => {
    if (audio !== waiting || waiting.state === "running") return;
    audio = null;
    waiting.close().catch(() => {});
  }, 400);
}
for (const type of ["pointerdown", "click", "keydown"]) addEventListener(type, wake, { capture: true });

function tone(ctx, { from, to = from, at = 0, length = 0.08, volume = 0.05, type = "sine" }) {
  const t = ctx.currentTime + 0.02 + at; // a tone set to start right now can lose its first moments
  const wave = ctx.createOscillator();
  const gain = ctx.createGain();
  wave.type = type;
  wave.frequency.setValueAtTime(from, t);
  wave.frequency.exponentialRampToValueAtTime(to, t + length);
  gain.gain.setValueAtTime(0.0001, t);
  gain.gain.exponentialRampToValueAtTime(volume * LOUDNESS, t + 0.006);
  gain.gain.exponentialRampToValueAtTime(0.0001, t + length);
  wave.connect(gain).connect(ctx.destination);
  wave.start(t);
  wave.stop(t + length + 0.02);
}

const SOUNDS = {
  hover: [{ from: 1500, to: 1250, length: 0.03, volume: 0.012 }],
  press: [{ from: 420, to: 210, length: 0.07, volume: 0.06, type: "triangle" }],
  go: [{ from: 300, to: 450, length: 0.12, volume: 0.045 }, { from: 600, at: 0.05, length: 0.14, volume: 0.025 }],
  open: [0, 1, 2].map((i) => ({ from: 380 + i * 130, at: i * 0.035, length: 0.07, volume: 0.035 })),
  close: [0, 1, 2].map((i) => ({ from: 640 - i * 130, at: i * 0.035, length: 0.07, volume: 0.03 })),
  on: [{ from: 440, length: 0.07, volume: 0.04 }, { from: 660, at: 0.07, length: 0.12, volume: 0.04 }],
  off: [{ from: 660, length: 0.07, volume: 0.035 }, { from: 440, at: 0.07, length: 0.12, volume: 0.035 }],
  done: [{ from: 523, length: 0.12, volume: 0.04 }, { from: 784, at: 0.09, length: 0.22, volume: 0.04 }],
  error: [{ from: 190, to: 150, length: 0.16, volume: 0.06, type: "triangle" }],
  wave: [{ from: 520, to: 220, length: 0.42, volume: 0.08, type: "triangle" }, { from: 160, to: 60, length: 0.42, volume: 0.08 }, { from: 900, to: 300, length: 0.16, volume: 0.03 }],
};

export function play(name) {
  if (!sound.value) return;
  const ctx = audio;
  if (!ctx || (name === "hover" && ctx.state !== "running")) return;
  if (name === "hover") {
    if (performance.now() - lastHover < 70) return;
    lastHover = performance.now();
  }
  SOUNDS[name].forEach((part) => tone(ctx, part));
}
