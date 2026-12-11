"use strict";

(() => {
  const form = document.getElementById("quest-filters");
  const search = document.getElementById("quest-search");
  const waterbody = document.getElementById("quest-waterbody");
  const results = document.getElementById("quest-results");
  const status = document.getElementById("quest-filter-status");
  const groupStates = new Map();
  let timer;
  let pending;

  function setFilters(url) {
    for (const [name, value] of [["q", search.value.trim()], ["waterbody", waterbody.value]]) {
      if (value) {
        url.searchParams.set(name, value);
      } else {
        url.searchParams.delete(name);
      }
    }
    return url;
  }

  async function refresh(url) {
    const controller = new AbortController();
    pending = controller;
    try {
      const response = await fetch(url, { signal: controller.signal });
      if (!response.ok) throw new Error("Quest request failed");
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const updated = page.getElementById("quest-results");
      if (!updated) throw new Error("Quest results missing");
      if (controller.signal.aborted) return;

      for (const group of results.querySelectorAll("details[data-quest-group]")) {
        groupStates.set(group.dataset.questGroup, group.open);
      }
      for (const group of updated.querySelectorAll("details[data-quest-group]")) {
        group.open = groupStates.get(group.dataset.questGroup) ?? group.open;
      }
      results.replaceChildren(...updated.childNodes);
      history.replaceState(history.state, "", url);
    } catch (error) {
      if (!controller.signal.aborted) {
        status.textContent = "Не удалось обновить задания. Измените фильтр или нажмите Enter в поле поиска.";
        status.hidden = false;
      }
    } finally {
      if (pending === controller) pending = undefined;
    }
  }

  function scheduleRefresh(delay) {
    clearTimeout(timer);
    pending?.abort();
    status.hidden = true;

    for (const tab of results.querySelectorAll("#quest-tabs a")) {
      tab.href = setFilters(new URL(tab.href)).href;
    }
    const url = setFilters(new URL(location.href));
    if (delay) {
      timer = setTimeout(() => refresh(url), delay);
    } else {
      refresh(url);
    }
  }

  search.addEventListener("input", (event) => {
    if (!event.isComposing) scheduleRefresh(350);
  });
  search.addEventListener("compositionend", () => scheduleRefresh(350));
  waterbody.addEventListener("change", () => scheduleRefresh(0));
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    scheduleRefresh(0);
  });
})();
