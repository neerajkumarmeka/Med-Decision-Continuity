"use strict";

const form = document.querySelector("#pharmacy-form");
const action = document.querySelector("#review-action");
const history = document.querySelector("#review-history");
const feedback = document.querySelector("#review-feedback");
const labels = new Map(Array.from(action.options, (option) => [option.value, option.text]));
labels.delete("");
const storageKey = "mdc:case-006:pharmacy-review:v1";
let entries = [];

try {
  const saved = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
  if (Array.isArray(saved)) {
    entries = saved.filter((entry) =>
      entry && labels.has(entry.action) && typeof entry.timestamp === "string"
      && Number.isFinite(Date.parse(entry.timestamp))
    );
  }
} catch {
  feedback.textContent = "Saved review history is unavailable in this browser.";
}

function renderHistory() {
  history.replaceChildren();
  for (const entry of entries) {
    const item = document.createElement("li");
    const time = document.createElement("time");
    time.dateTime = entry.timestamp;
    time.textContent = new Date(entry.timestamp).toLocaleString();
    item.append(labels.get(entry.action), " · ", time);
    history.append(item);
  }
  document.querySelector("#review-empty").hidden = entries.length > 0;
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!labels.has(action.value)) return;

  entries.unshift({ action: action.value, timestamp: new Date().toISOString() });
  renderHistory();
  form.reset();

  try {
    localStorage.setItem(storageKey, JSON.stringify(entries));
    feedback.textContent = "Simulated action saved in this browser.";
  } catch {
    feedback.textContent = "Action recorded for this visit. Browser storage is unavailable.";
  }
});

renderHistory();
form.hidden = false;
