/*
 * Primordia observatory: play, pause, step, start a new world and fire shocks.
 * Every rule stays on the server; this file only asks for a fresh HTML fragment.
 */
(() => {
  "use strict";

  const live = document.getElementById("live");
  const playButton = document.getElementById("play-toggle");
  const statusLine = document.getElementById("status");
  const speedInput = document.getElementById("speed");
  const speedValue = document.getElementById("speed-value");
  const dialog = document.getElementById("new-world-dialog");
  const toast = document.getElementById("toast");
  const soundButton = document.getElementById("sound-toggle");
  const openSaveInput = document.getElementById("open-save");
  const startForm = document.getElementById("new-world-form");
  const sort = document.body.dataset.sort || "alive";
  const SOUND_KEY = "primordia-sound";
  const SPEED_KEY = "primordia-speed";
  const SCROLL_AREAS = [".map-scroll", ".table-wrap", ".chart-scroll", ".tree-container"];
  const NOTICE_HOLD_MS = 4500;
  const pageNotice = live ? live.querySelector(".notice") : null;
  let noticeUntil = pageNotice ? Date.now() + NOTICE_HOLD_MS : 0;
  if (pageNotice) {
    window.setTimeout(() => {
      if (pageNotice.parentNode) {
        pageNotice.remove();
      }
    }, NOTICE_HOLD_MS);
  }

  let playing = false;
  let speed = Number(speedInput ? speedInput.value : 8) || 8;
  let timer = null;
  let busy = false;
  let pendingStep = 0;
  let pendingNotice = "";
  let toastTimer = null;
  let soundOn = readSound();
  let audioContext = null;
  let mapIndex = 0;
  let mapSelected = false;

  const CUES = {
    toggle: [{ freq: 587.33, ms: 60 }],
    play: [{ freq: 523.25, ms: 70 }, { freq: 783.99, ms: 90 }],
    pause: [{ freq: 392.0, ms: 80 }],
    step: [{ freq: 659.25, ms: 35 }],
    shock: [{ freq: 196.0, ms: 160, type: "sawtooth" }, { freq: 98.0, ms: 220 }],
    shock_meteor: [{ freq: 130.81, ms: 140, type: "sawtooth" }, { freq: 98.0, ms: 200 }],
    shock_bloom: [{ freq: 523.25, ms: 80 }, { freq: 659.25, ms: 120 }],
    shock_cull: [{ freq: 329.63, ms: 100 }, { freq: 220.0, ms: 160 }],
    shock_introduce: [{ freq: 440.0, ms: 80 }, { freq: 554.37, ms: 110 }],
    shock_predators: [{ freq: 174.61, ms: 120, type: "sawtooth" }, { freq: 130.81, ms: 180 }],
    shock_ice_age: [{ freq: 392.0, ms: 120 }, { freq: 293.66, ms: 180 }],
    shock_radiation_burst: [{ freq: 880.0, ms: 80 }, { freq: 1108.73, ms: 130 }],
    error: [{ freq: 146.83, ms: 180, type: "square" }],
    speciation: [{ freq: 880.0, ms: 90 }, { freq: 1174.66, ms: 140 }],
    extinction: [{ freq: 220.0, ms: 160 }, { freq: 164.81, ms: 220 }],
  };

  function showToast(message, isError = false) {
    if (!toast || !message) {
      return;
    }
    toast.textContent = message;
    toast.classList.toggle("error", Boolean(isError));
    toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove("show"), 4500);
  }

  function ensureAudio() {
    if (audioContext) {
      if (audioContext.state === "suspended") {
        audioContext.resume();
      }
      return audioContext;
    }
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context) {
      return null;
    }
    audioContext = new Context();
    return audioContext;
  }

  function cue(kind) {
    if (!soundOn) {
      return;
    }
    const tones = CUES[kind];
    const context = ensureAudio();
    if (!context || !tones) {
      return;
    }
    let at = context.currentTime + 0.01;
    for (const tone of tones) {
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      const end = at + tone.ms / 1000;
      oscillator.type = tone.type || "sine";
      oscillator.frequency.setValueAtTime(tone.freq, at);
      gain.gain.setValueAtTime(0.0001, at);
      gain.gain.exponentialRampToValueAtTime(0.06, at + 0.01);
      gain.gain.exponentialRampToValueAtTime(0.0001, end);
      oscillator.connect(gain).connect(context.destination);
      oscillator.start(at);
      oscillator.stop(end + 0.02);
      at = end;
    }
  }

  function readSound() {
    try {
      return window.localStorage.getItem(SOUND_KEY) === "on";
    } catch (error) {
      return false;
    }
  }

  function readSpeed() {
    try {
      const stored = Number(window.localStorage.getItem(SPEED_KEY));
      return Number.isInteger(stored) && stored >= 1 && stored <= 30 ? stored : 0;
    } catch (error) {
      return 0;
    }
  }

  const storedSpeed = readSpeed();
  if (storedSpeed && speedInput) {
    speed = storedSpeed;
    speedInput.value = String(storedSpeed);
    if (speedValue) {
      speedValue.textContent = `${storedSpeed}\u00d7`;
    }
  }

  function writeSound() {
    try {
      window.localStorage.setItem(SOUND_KEY, soundOn ? "on" : "off");
    } catch (error) {
      // Storage can be blocked; the toggle still works for this page.
    }
  }

  function describeSound() {
    if (!soundButton) {
      return;
    }
    soundButton.textContent = soundOn ? "Sound on" : "Sound off";
    soundButton.setAttribute("aria-pressed", soundOn ? "true" : "false");
  }

  function setSound(value) {
    soundOn = Boolean(value);
    writeSound();
    describeSound();
    if (soundOn) {
      cue("toggle");
    }
  }

  function eventCounters() {
    const values = live ? live.querySelectorAll(".meter .stat .value") : [];
    return {
      speciations: Number(values[3] ? values[3].textContent : 0),
      extinctions: Number(values[4] ? values[4].textContent : 0),
    };
  }

  function ticksPerPulse() {
    return Math.max(1, Math.round(speed / 2));
  }

  function describeStatus() {
    if (!statusLine) {
      return;
    }
    statusLine.textContent = playing ? `playing ${speed}x` : "paused";
    statusLine.dataset.state = playing ? "playing" : "paused";
  }

  function describeMapTile(text) {
    const line = document.getElementById("map-status");
    if (line) {
      line.textContent = text;
    }
  }

  function applyMapSelection() {
    const map = live ? live.querySelector(".map") : null;
    if (!map) {
      return;
    }
    const tiles = map.querySelectorAll(".tile");
    if (!mapSelected || !tiles.length) {
      tiles.forEach((tile) => tile.classList.remove("selected"));
      return;
    }
    mapIndex = Math.max(0, Math.min(mapIndex, tiles.length - 1));
    tiles.forEach((tile, index) => {
      tile.classList.toggle("selected", index === mapIndex);
    });
    const tile = tiles[mapIndex];
    if (tile) {
      describeMapTile(`inspecting tile ${tile.getAttribute("title") || mapIndex}`);
      const panel = map.closest(".map-scroll");
      if (panel) {
        const tileBox = tile.getBoundingClientRect();
        const panelBox = panel.getBoundingClientRect();
        const margin = 2;
        if (tileBox.left < panelBox.left + margin) {
          panel.scrollLeft -= panelBox.left + margin - tileBox.left;
        } else if (tileBox.right > panelBox.right - margin) {
          panel.scrollLeft += tileBox.right - (panelBox.right - margin);
        }
        if (tileBox.top < panelBox.top + margin) {
          panel.scrollTop -= panelBox.top + margin - tileBox.top;
        } else if (tileBox.bottom > panelBox.bottom - margin) {
          panel.scrollTop += tileBox.bottom - (panelBox.bottom - margin);
        }
      }
    }
  }

  function moveMapSelection(dx, dy) {
    const map = live ? live.querySelector(".map") : null;
    if (!map) {
      return;
    }
    const width = Number(map.dataset.width) || 0;
    const height = Number(map.dataset.height) || 0;
    if (!width || !height) {
      return;
    }
    mapSelected = true;
    const x = Math.max(0, Math.min(width - 1, (mapIndex % width) + dx));
    const y = Math.max(0, Math.min(height - 1, Math.floor(mapIndex / width) + dy));
    mapIndex = y * width + x;
    applyMapSelection();
  }

  function captureScroll() {
    return SCROLL_AREAS.map((selector) =>
      Array.from(live ? live.querySelectorAll(selector) : [],
                 (node) => [node.scrollLeft, node.scrollTop]));
  }

  function restoreScroll(saved) {
    if (!live) {
      return;
    }
    SCROLL_AREAS.forEach((selector, area) => {
      const nodes = live.querySelectorAll(selector);
      saved[area].forEach(([left, top], index) => {
        const node = nodes[index];
        if (node) {
          node.scrollLeft = left;
          node.scrollTop = top;
        }
      });
    });
  }

  function captureFormValues() {
    const values = {};
    if (!live) {
      return values;
    }
    live.querySelectorAll('form[action^="/god/"]').forEach((form) => {
      const action = form.getAttribute("action");
      form.querySelectorAll("input[name]").forEach((input) => {
        values[action + "::" + input.name] = input.value;
      });
    });
    return values;
  }

  function restoreFormValues(values) {
    if (!live) {
      return;
    }
    live.querySelectorAll('form[action^="/god/"]').forEach((form) => {
      const action = form.getAttribute("action");
      form.querySelectorAll("input[name]").forEach((input) => {
        const key = action + "::" + input.name;
        if (Object.prototype.hasOwnProperty.call(values, key)) {
          input.value = values[key];
        }
      });
    });
  }

  function schedule() {
    window.clearInterval(timer);
    timer = null;
    if (playing) {
      timer = window.setInterval(pulse, 500);
    }
  }

  function setPlaying(value) {
    playing = Boolean(value);
    if (playButton) {
      playButton.textContent = playing ? "Pause" : "Play";
      playButton.setAttribute("aria-pressed", playing ? "true" : "false");
    }
    describeStatus();
    schedule();
  }

  async function load(step, notice = "") {
    if (!live) {
      return null;
    }
    if (busy) {
      pendingStep += Number(step) || 0;
      if (notice) {
        pendingNotice = notice;
      }
      return null;
    }
    busy = true;
    try {
      let url = `/live?step=${encodeURIComponent(step)}&sort=${encodeURIComponent(sort)}`;
      if (notice) {
        url += `&notice=${encodeURIComponent(notice)}`;
      }
      const response = await fetch(url, {
        cache: "no-store",
        headers: { "X-Primordia-UI": "1" },
      });
      if (!response.ok) {
        let message = `request failed (${response.status})`;
        try {
          const data = await response.json();
          message = data.why || data.error || message;
        } catch (ignored) {
          /* a plain error page keeps the status message */
        }
        throw new Error(message);
      }
      const before = eventCounters();
      const mapWasFocused = live.querySelector(".map") === document.activeElement;
      const focusedNode = document.activeElement && document.activeElement.closest
        ? document.activeElement.closest(".node") : null;
      const focusedSpecies = focusedNode ? focusedNode.dataset.species : "";
      const scroll = captureScroll();
      const formValues = captureFormValues();
      live.innerHTML = await response.text();
      const freshNotice = live.querySelector(".notice");
      if (freshNotice) {
        noticeUntil = 0;
      } else if (pageNotice && Date.now() < noticeUntil) {
        live.prepend(pageNotice);
      }
      restoreScroll(scroll);
      restoreFormValues(formValues);
      applyMapSelection();
      if (mapWasFocused) {
        const map = live.querySelector(".map");
        if (map) {
          map.focus({ preventScroll: true });
        }
      }
      if (focusedSpecies) {
        const node = Array.from(live.querySelectorAll(".node"))
          .find((candidate) => candidate.dataset.species === focusedSpecies);
        if (node) {
          node.focus({ preventScroll: true });
        }
      }
      const after = eventCounters();
      if (after.speciations > before.speciations) {
        cue("speciation");
      } else if (after.extinctions > before.extinctions) {
        cue("extinction");
      }
      return true;
    } catch (error) {
      showToast(error.message || "the observatory did not answer", true);
      return false;
    } finally {
      busy = false;
      if (pendingStep > 0 || pendingNotice) {
        const nextStep = pendingStep;
        const nextNotice = pendingNotice;
        pendingStep = 0;
        pendingNotice = "";
        return await load(nextStep, nextNotice);
      }
    }
  }

  async function pulse() {
    if (!playing || busy) {
      return;
    }
    const ok = await load(ticksPerPulse());
    if (ok === false) {
      setPlaying(false);
    }
  }

  async function fetchJson(url, options) {
    const response = await fetch(url, options);
    let data = null;
    const type = response.headers.get("content-type") || "";
    if (type.includes("application/json")) {
      data = await response.json();
    }
    if (!response.ok) {
      const message = data && (data.why || data.error);
      throw new Error(message || `request failed (${response.status})`);
    }
    return data;
  }

  function formBody(form) {
    // The server parses urlencoded pairs; FormData alone would post multipart.
    return new URLSearchParams(new FormData(form));
  }

  async function openSave(file) {
    try {
      const data = await fetchJson("/load", {
        method: "POST",
        body: await file.text(),
        headers: { "Content-Type": "application/json", "X-Primordia-UI": "1" },
      });
      const notice = (data && data.notice) || "save opened";
      window.location.assign("/?play=1&notice=" + encodeURIComponent(notice));
    } catch (error) {
      showToast(error.message || "the save could not be opened", true);
    }
  }

  async function createWorld(form) {
    const submit = form.querySelector('button[type="submit"]');
    if (submit) {
      submit.disabled = true;
    }
    try {
      const data = await fetchJson("/new", {
        method: "POST",
        body: formBody(form),
        headers: { "X-Primordia-UI": "1" },
      });
      const notice = (data && data.notice) || "new world started";
      showToast(notice);
      window.location.assign("/?play=1&notice=" + encodeURIComponent(notice));
    } catch (error) {
      showToast(error.message || "the world could not start", true);
    } finally {
      if (submit) {
        submit.disabled = false;
      }
    }
  }

  async function fire(form) {
    const action = new URL(form.getAttribute("action"), window.location.href).pathname;
    const submit = form.querySelector("button");
    if (submit) {
      submit.disabled = true;
    }
    try {
      const data = await fetchJson(action, {
        method: "POST",
        body: formBody(form),
        headers: { "X-Primordia-UI": "1" },
      });
      const name = action.split("/").pop();
      cue(CUES["shock_" + name] ? "shock_" + name : "shock");
      const notice = (data && data.notice) || "";
      await load(0, notice);
      if (notice) {
        showToast(notice);
      }
    } catch (error) {
      cue("error");
      showToast(error.message || "the intervention was refused", true);
    } finally {
      if (submit) {
        submit.disabled = false;
      }
    }
  }

  function openStartDialog() {
    setPlaying(false);
    if (!dialog) {
      return;
    }
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
  }

  function closeStartDialog() {
    if (!dialog) {
      return;
    }
    if (typeof dialog.close === "function") {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
    }
  }

  document.addEventListener("click", (event) => {
    const target = event.target.closest("button, a");
    if (!target) {
      return;
    }
    if (target.id === "play-toggle") {
      setPlaying(!playing);
      cue(playing ? "play" : "pause");
      return;
    }
    if (target.id === "sound-toggle") {
      setSound(!soundOn);
      return;
    }
    if (target.id === "open-save-button") {
      if (openSaveInput) {
        openSaveInput.click();
      }
      return;
    }
    if (target.matches('a[href="/save"]')) {
      const world = document.querySelector(".world-id");
      const tick = document.querySelector(".stat.tick .value");
      const kills = document.querySelector('[data-stat="kills"] .value');
      const water = document.body.dataset.water;
      showToast(`save: ${world ? world.textContent.trim() : "world"}`
                + ` at tick ${tick ? tick.textContent.trim() : "?"}`
                + (kills ? ` · ${kills.textContent.trim()} kills` : "")
                + (water ? ` · water ${Number((Number(water) * 100).toFixed(1))}%` : ""));
      return;
    }
    if (target.id === "new-world-button") {
      openStartDialog();
      return;
    }
    if (target.id === "new-world-cancel") {
      closeStartDialog();
      return;
    }
    const preset = target.closest("[data-preset]");
    if (preset) {
      document.querySelectorAll("button[data-preset]").forEach((button) => {
        button.setAttribute("aria-pressed", button === preset ? "true" : "false");
      });
      const form = startForm;
      if (form) {
        form.elements.founders.value = preset.dataset.founders;
        form.elements.width.value = preset.dataset.width;
        form.elements.height.value = preset.dataset.height;
        form.elements.water.value = preset.dataset.water;
      }
      return;
    }
    const step = target.getAttribute("data-step");
    if (step) {
      setPlaying(false);
      cue("step");
      load(Number(step));
    }
  });

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) {
      return;
    }
    if (form.id === "new-world-form") {
      event.preventDefault();
      createWorld(form);
      return;
    }
    const action = form.getAttribute("action") || "";
    if (action.startsWith("/god/")) {
      event.preventDefault();
      fire(form);
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) {
      return;
    }
    const tag = (event.target.tagName || "").toLowerCase();
    if (["input", "textarea", "select", "button", "a"].includes(tag)
        || event.target.isContentEditable || (dialog && dialog.open)) {
      return;
    }
    if (event.code === "Space") {
      event.preventDefault();
      setPlaying(!playing);
      cue(playing ? "play" : "pause");
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      setPlaying(false);
      cue("step");
      load(1);
    } else if (event.key.toLowerCase() === "n") {
      event.preventDefault();
      openStartDialog();
    } else if (event.key.toLowerCase() === "s") {
      event.preventDefault();
      setSound(!soundOn);
    }
  });

  if (speedInput) {
    speedInput.addEventListener("input", () => {
      speed = Number(speedInput.value) || 1;
      if (speedValue) {
        speedValue.textContent = `${speed}\u00d7`;
      }
      try {
        window.localStorage.setItem(SPEED_KEY, String(speed));
      } catch (error) {
        // Storage can be blocked; the slider still works for this page.
      }
      if (playing) {
        schedule();
        describeStatus();
      }
    });
  }

  if (live) {
    live.addEventListener("focusin", (event) => {
      if (event.target.matches(".map")) {
        if (!mapSelected) {
          mapSelected = true;
          mapIndex = 0;
        }
        applyMapSelection();
      }
      if (playing && event.target.matches("input, select, textarea")) {
        setPlaying(false);
      }
    });
    live.addEventListener("keydown", (event) => {
      if (!event.target.matches(".map")) {
        return;
      }
      const moves = {
        ArrowRight: [1, 0],
        ArrowLeft: [-1, 0],
        ArrowDown: [0, 1],
        ArrowUp: [0, -1],
      };
      const move = moves[event.key];
      if (!move) {
        return;
      }
      event.preventDefault();
      moveMapSelection(move[0], move[1]);
    });
  }

  if (openSaveInput) {
    openSaveInput.addEventListener("change", () => {
      const file = openSaveInput.files && openSaveInput.files[0];
      if (file) {
        openSave(file);
      }
      openSaveInput.value = "";
    });
  }

  if (startForm) {
    startForm.addEventListener("input", () => {
      startForm.querySelectorAll("button[data-preset]").forEach((button) => {
        button.setAttribute("aria-pressed", "false");
      });
    });
  }

  describeSound();
  if (document.body.dataset.autoplay === "1") {
    setPlaying(true);
  } else {
    describeStatus();
  }
})();
