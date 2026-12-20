"use strict";

const el = id => document.getElementById(id);
const sky = el("sky");
const lanes = Array.from({length: 5}, () => {
  const lane = document.createElement("div");
  lane.className = "lane";
  el("lanes").append(lane);
  return lane;
});
const duration = 45;
let best = 0;
try {
  best = Number(localStorage.getItem("moonshift-best")) || 0;
} catch { /* Storage is optional in private windows. */ }

let state = "ready";
let lane = 2;
let score, lives, streak, elapsed, nextWave, lastFrame;
let drops = [];

function position(index) {
  return (index * 20 + 10) + "%";
}

function move(target) {
  lanes[lane].classList.remove("active");
  lane = Math.max(0, Math.min(lanes.length - 1, target));
  lanes[lane].classList.add("active");
  el("cat").style.left = position(lane);
}

function updateHud() {
  el("score").textContent = score;
  el("time").textContent = Math.max(0, Math.ceil(duration - elapsed));
  el("lives").textContent = "♥".repeat(lives);
}

function spawn(index, type, travel) {
  const node = document.createElement("div");
  node.className = "drop " + type;
  if (type === "block") node.textContent = "×";
  node.style.left = position(index);
  sky.append(node);
  drops.push({node, index, type, start: elapsed, travel});
}

function wave() {
  const travel = 2.25 - elapsed / duration;
  if (elapsed + travel > duration) return;
  const available = [0, 1, 2, 3, 4];
  function pick() {
    const index = Math.floor(Math.random() * available.length);
    return available.splice(index, 1)[0];
  }
  spawn(pick(), "star", travel);
  spawn(pick(), "block", travel);
  if (elapsed > 20) spawn(pick(), "block", travel);
  nextWave = elapsed + 1.35 - elapsed / duration * 0.57;
}

function feedback(text) {
  const pop = document.createElement("span");
  pop.className = "pop";
  pop.textContent = text;
  pop.style.left = position(lane);
  sky.append(pop);
  const animation = pop.animate([{top:"70%"}, {top:"61%", opacity:0}], 480);
  animation.onfinish = () => pop.remove();
}

function resolve(drop) {
  drop.node.remove();
  if (drop.index !== lane) {
    if (drop.type === "star") streak = 0;
    return;
  }
  if (drop.type === "block") {
    lives--;
    streak = 0;
    feedback("−♥");
  } else {
    streak++;
    const points = 10 * Math.min(streak, 5);
    score += points;
    feedback("+" + points);
  }
}

function showPanel(title, message, button) {
  el("panel").hidden = false;
  el("pause").disabled = true;
  el("record").textContent = "BEST · " + best;
  document.querySelector("h1").textContent = title;
  el("message").textContent = message;
  el("play").textContent = button;
  el("play").focus({preventScroll:true});
}

function finish() {
  state = "finished";
  for (const drop of drops) drop.node.remove();
  drops = [];
  const record = score > best;
  best = Math.max(score, best);
  try {
    localStorage.setItem("moonshift-best", best);
  } catch { /* Keep the session record in memory. */ }
  showPanel(lives ? "Shift complete!" : "Out of lives", score + " points" + (record ? " · New personal best!" : ""), "↻ Play again");
}

function frame(now) {
  if (state !== "playing") return;
  elapsed += Math.min(0.1, (now - lastFrame) / 1000);
  lastFrame = now;
  if (elapsed >= nextWave) wave();
  drops = drops.filter(drop => {
    const progress = (elapsed - drop.start) / drop.travel;
    drop.node.style.top = (9 + progress * 76) + "%";
    if (progress < 1) return true;
    resolve(drop);
    return false;
  });
  updateHud();
  if (lives <= 0 || elapsed >= duration) finish();
}

function start() {
  if (state === "playing") return;
  if (state !== "paused") {
    score = elapsed = streak = nextWave = 0;
    lives = 3;
    move(2);
    updateHud();
  }
  state = "playing";
  lastFrame = performance.now();
  el("panel").hidden = true;
  el("pause").disabled = false;
}

function pause() {
  if (state !== "playing") return;
  state = "paused";
  showPanel("Paused", "Your cat is taking a breather.", "▶ Resume");
}

function tick(now) {
  frame(now);
  requestAnimationFrame(tick);
}
el("play").onclick = start;
el("pause").onclick = pause;
el("left").onclick = () => { if (state === "playing") move(lane - 1); };
el("right").onclick = () => { if (state === "playing") move(lane + 1); };
sky.addEventListener("pointerdown", event => {
  if (state !== "playing") return;
  const bounds = sky.getBoundingClientRect();
  move(Math.floor(5 * (event.clientX - bounds.left) / bounds.width));
});
document.addEventListener("keydown", event => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  if (event.key === "Escape" || event.key.toLowerCase() === "p") {
    if (event.repeat) return;
    if (state === "paused") start();
    else pause();
  }
  if (event.code === "Space" && event.target.tagName !== "BUTTON" && !event.repeat) {
    event.preventDefault();
    if (state === "playing") pause();
    else start();
  }
  if (state !== "playing") return;
  if (["ArrowLeft", "ArrowRight", "a", "d"].includes(event.key)) {
    event.preventDefault();
    move(lane + (["ArrowLeft", "a"].includes(event.key) ? -1 : 1));
  }
});
document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
el("record").textContent = "BEST · " + best;
move(2);
requestAnimationFrame(tick);
