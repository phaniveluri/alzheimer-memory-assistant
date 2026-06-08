/* ============================================================
   Remember — A quiet companion
   ------------------------------------------------------------
   Plain JavaScript. No build step. Open in Chrome or Edge.
   ============================================================ */

/* Same-origin FastAPI endpoint. */
const API_URL = "/ask";

/* ---------- Response classification ---------- */
const SILENT_IGNORE = "ignored.";
const SAVE_RESPONSES = ["saved memory.", "updated memory."];

/* ---------- Timing for the listening loop ---------- */
const RESTART_AFTER_SPEAK = 1200;  // longer pause so the mic ignores the assistant's own voice
const RESTART_DEFAULT     = 700;

/* ---------- Elements ---------- */
const $ = (id) => document.getElementById(id);

const voiceToggle   = $("voiceToggle");
const voiceLabel    = $("voiceLabel");
const modePatient   = $("modePatient");
const modeCaregiver = $("modeCaregiver");
const modeSwitch    = document.querySelector(".modeswitch");
const patientPanel  = $("patientPanel");
const caregiverPanel= $("caregiverPanel");

const micWrap       = $("micWrap");
const micBtn        = $("micBtn");
const statusLine    = $("statusLine");
const statusText    = $("statusText");
const answerCard    = $("answerCard");
const answerText    = $("answerText");
const notice        = $("notice");
const quietStatus   = $("quietStatus");
const continuousToggle = $("continuousToggle");
const stopListenBtn = $("stopListenBtn");
const stopSpeakBtn  = $("stopSpeakBtn");
const patientRemindersBtn = $("patientRemindersBtn");
const patientSummaryBtn = $("patientSummaryBtn");

const cgInput       = $("cgInput");
const cgSendBtn     = $("cgSendBtn");
const cgStatus      = $("cgStatus");
const cgResponse    = $("cgResponse");
const cgResponseText= $("cgResponseText");
const caregiverAuth = $("caregiverAuth");
const caregiverTools = $("caregiverTools");
const caregiverPin = $("caregiverPin");
const caregiverLoginBtn = $("caregiverLoginBtn");
const caregiverLogoutBtn = $("caregiverLogoutBtn");
const caregiverAuthStatus = $("caregiverAuthStatus");
const reminderInput = $("reminderInput");
const addReminderBtn = $("addReminderBtn");
const viewRemindersBtn = $("viewRemindersBtn");

/* ---------- State ---------- */
let mode          = "patient";   // "patient" | "caregiver"
let voiceOutputOn = true;
let continuousOn  = true;        // "Always listening"
let appState      = "ready";     // "ready" | "listening" | "thinking" | "speaking"

let sessionActive = false;       // the patient has started a listening session
let recognition   = null;
let recognitionRunning = false;
let lastTranscript = "";
let restartTimer  = null;
let caregiverUnlocked = localStorage.getItem("caregiverUnlocked") === "true";

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

/* ============================================================
   App state -> visuals
   ============================================================ */
function setState(s) {
  appState = s;
  micWrap.classList.remove("is-listening", "is-thinking", "is-speaking");
  statusLine.className = "status-line s-" + s;

  if (s === "listening") { micWrap.classList.add("is-listening"); statusText.textContent = "Listening…"; }
  else if (s === "thinking") { micWrap.classList.add("is-thinking"); statusText.textContent = "Thinking…"; }
  else if (s === "speaking") { micWrap.classList.add("is-speaking"); statusText.textContent = "Speaking…"; }
  else { statusText.textContent = sessionActive ? "Ready" : "Ready"; }

  micBtn.setAttribute("aria-label", s === "listening" ? "Listening — tap to stop" : "Tap to speak");
}

function showAnswer(text) {
  answerText.textContent = text;
  answerCard.hidden = false;
}

let quietTimer = null;
function showQuietStatus(text) {
  quietStatus.textContent = text;
  quietStatus.classList.add("show");
  clearTimeout(quietTimer);
  quietTimer = setTimeout(() => {
    quietStatus.classList.remove("show");
    quietStatus.textContent = "";
  }, 4000);
}

function showNotice(text) { notice.textContent = text; notice.hidden = false; }
function clearNotice() { notice.hidden = true; notice.textContent = ""; }

/* ============================================================
   Talking to the backend
   ============================================================ */
async function askBackend(text) {
  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "ngrok-skip-browser-warning": "true",
      },
      body: JSON.stringify({ text: text }),
    });
    if (!response.ok) throw new Error("status " + response.status);
    const data = await response.json();
    const answer = (data && typeof data.answer === "string") ? data.answer : "";
    handleResponse(answer);
  } catch (err) {
    console.error("Backend request failed:", err);
    handleError("I can't reach the assistant right now. Please try again in a moment.");
  }
}

/* Decide what to show / speak based on the backend answer. */
function handleResponse(answer) {
  const norm = (answer || "").trim().toLowerCase();

  // 1) "Ignored." -> do absolutely nothing visible or audible.
  if (norm === SILENT_IGNORE) {
    finishTurn(/*spoke*/ false);
    return;
  }

  // 2) Memory saves -> tiny quiet status, never spoken.
  if (SAVE_RESPONSES.includes(norm)) {
    if (mode === "caregiver") { cgQuiet("Memory saved."); }
    else { showQuietStatus("Memory saved."); }
    finishTurn(false);
    return;
  }

  // 3) Everything else is a real, useful answer.
  if (mode === "caregiver") {
    cgResponseText.textContent = answer;
    cgResponse.hidden = false;
    finishTurn(false);                  // caregiver mode is a quiet text tool
    return;
  }

  // Patient mode: show the card, and speak if voice output is on.
  showAnswer(answer);
  if (voiceOutputOn) {
    speak(answer);                      // speak() handles finishTurn when done
  } else {
    finishTurn(false);
  }
}

function handleError(message) {
  if (mode === "caregiver") {
    cgResponseText.textContent = message;
    cgResponse.hidden = false;
  } else {
    showNotice(message);
  }
  finishTurn(false);
}

/* After a turn: return to ready and (in patient mode) maybe resume listening. */
function finishTurn(spoke) {
  setState("ready");
  if (mode === "patient") maybeRestartListening(spoke);
}

/* ============================================================
   Voice OUTPUT — SpeechSynthesis
   ============================================================ */
function speak(text) {
  if (!("speechSynthesis" in window)) { finishTurn(false); return; }

  window.speechSynthesis.cancel();
  abortRecognition();                   // never listen while we speak

  const u = new SpeechSynthesisUtterance(text);
  u.rate = 0.95; u.pitch = 1.0; u.lang = "en-US";

  u.onstart = () => { setState("speaking"); stopSpeakBtn.hidden = false; answerCard.classList.add("speaking"); };
  const done = () => {
    stopSpeakBtn.hidden = true;
    answerCard.classList.remove("speaking");
    finishTurn(true);                   // resume listening after a longer pause
  };
  u.onend = done;
  u.onerror = done;

  window.speechSynthesis.speak(u);
}

function stopSpeaking() {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  stopSpeakBtn.hidden = true;
  answerCard.classList.remove("speaking");
}

stopSpeakBtn.addEventListener("click", () => {
  stopSpeaking();
  finishTurn(false);
});

/* Voice Output ON/OFF */
voiceToggle.addEventListener("click", () => {
  voiceOutputOn = !voiceOutputOn;
  voiceToggle.classList.toggle("is-on", voiceOutputOn);
  voiceToggle.setAttribute("aria-pressed", String(voiceOutputOn));
  voiceLabel.textContent = voiceOutputOn ? "Voice On" : "Voice Off";
  if (!voiceOutputOn) stopSpeaking();
});

/* ============================================================
   Voice INPUT — SpeechRecognition (Chrome / Edge)
   ============================================================ */
function buildRecognition() {
  const rec = new SpeechRecognition();
  rec.lang = "en-US";
  rec.continuous = false;       // one utterance at a time; WE manage the loop
  rec.interimResults = false;
  rec.maxAlternatives = 1;

  rec.onstart = () => { recognitionRunning = true; clearNotice(); setState("listening"); };

  rec.onresult = (event) => {
    const res = event.results[event.results.length - 1];
    if (res && res.isFinal) {
      lastTranscript = (res[0].transcript || "").trim();
      try { rec.stop(); } catch (e) {}
    }
  };

  rec.onerror = (event) => {
    recognitionRunning = false;
    if (event.error === "not-allowed" || event.error === "service-not-allowed") {
      sessionActive = false;
      showNotice("Microphone access is blocked. Please allow the microphone in your browser, then tap the circle again.");
      setState("ready");
    }
    // "no-speech", "aborted", "audio-capture" are handled quietly by onend.
  };

  rec.onend = () => {
    recognitionRunning = false;
    const text = lastTranscript; lastTranscript = "";
    if (text) {
      setState("thinking");
      askBackend(text);
    } else if (sessionActive && appState !== "speaking") {
      // No speech captured (e.g. silence) — quietly try again if still listening.
      maybeRestartListening(false);
    } else if (!sessionActive) {
      setState("ready");
    }
  };

  return rec;
}

function startListening() {
  if (mode !== "patient") return;
  if (!SpeechRecognition) {
    showNotice("Voice isn't supported in this browser. Please use Chrome or Edge, or switch to Caregiver mode to type.");
    return;
  }
  if (appState === "speaking") return;   // never listen while speaking
  if (recognitionRunning) return;
  clearTimeout(restartTimer);
  recognition = buildRecognition();
  try {
    recognition.start();                 // prompts for mic permission the first time
    recognitionRunning = true;
  } catch (e) {
    recognitionRunning = false;
  }
}

function abortRecognition() {
  if (recognition && recognitionRunning) { try { recognition.abort(); } catch (e) {} }
  recognitionRunning = false;
}

/* Resume listening if a session is active and continuous mode is on. */
function maybeRestartListening(afterSpeak) {
  clearTimeout(restartTimer);
  if (mode !== "patient") return;
  if (appState === "speaking") return;        // wait until speech finishes

  if (!sessionActive) { setState("ready"); return; }
  if (!continuousOn) { sessionActive = false; setState("ready"); return; }

  const delay = afterSpeak ? RESTART_AFTER_SPEAK : RESTART_DEFAULT;
  restartTimer = setTimeout(() => {
    if (mode === "patient" && sessionActive && continuousOn && appState !== "speaking") {
      startListening();
    }
  }, delay);
}

/* Mic button = start / stop a listening session */
function startSession() {
  if (!SpeechRecognition) {
    showNotice("Voice isn't supported in this browser. Please use Chrome or Edge, or switch to Caregiver mode to type.");
    return;
  }
  clearNotice();
  stopSpeaking();
  sessionActive = true;
  startListening();
}

function stopSession() {
  sessionActive = false;
  clearTimeout(restartTimer);
  abortRecognition();
  setState("ready");
}

micBtn.addEventListener("click", () => {
  if (sessionActive) stopSession();
  else startSession();
});

stopListenBtn.addEventListener("click", stopSession);
patientRemindersBtn.addEventListener("click", () => {
  stopSpeaking();
  setState("thinking");
  askBackend("What are my reminders?");
});
patientSummaryBtn.addEventListener("click", () => {
  stopSpeaking();
  setState("thinking");
  askBackend("What should I remember today?");
});

/* Continuous Listening ON/OFF */
continuousToggle.addEventListener("click", () => {
  continuousOn = !continuousOn;
  continuousToggle.classList.toggle("is-on", continuousOn);
  continuousToggle.setAttribute("aria-pressed", String(continuousOn));
  continuousToggle.querySelector("span:last-child").textContent =
    continuousOn ? "Always listening" : "Listen once";
});

/* Show the Stop-listening button only while a session is active. */
const refreshStopListen = () => { stopListenBtn.hidden = !sessionActive; };
setInterval(refreshStopListen, 300);

/* ============================================================
   Caregiver mode
   ============================================================ */
function refreshCaregiverAuth() {
  caregiverAuth.hidden = caregiverUnlocked;
  caregiverTools.hidden = !caregiverUnlocked;
  if (caregiverUnlocked) {
    caregiverAuthStatus.textContent = "";
  }
}

async function caregiverLogin() {
  const pin = caregiverPin.value.trim();
  if (!pin) {
    caregiverAuthStatus.textContent = "Enter the PIN.";
    caregiverAuthStatus.classList.add("show");
    caregiverPin.focus();
    return;
  }

  caregiverAuthStatus.textContent = "Checking...";
  caregiverAuthStatus.classList.add("show");

  try {
    const response = await fetch("/auth/caregiver", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin: pin }),
    });
    const data = await response.json();

    if (data && data.ok) {
      caregiverUnlocked = true;
      localStorage.setItem("caregiverUnlocked", "true");
      caregiverPin.value = "";
      refreshCaregiverAuth();
      cgQuiet("Caregiver mode unlocked.");
      return;
    }

    caregiverAuthStatus.textContent = (data && data.error) ? data.error : "Invalid PIN";
    caregiverAuthStatus.classList.add("show");
    caregiverPin.focus();
  } catch (err) {
    console.error("Caregiver auth failed:", err);
    caregiverAuthStatus.textContent = "Unable to check PIN.";
    caregiverAuthStatus.classList.add("show");
  }
}

function caregiverLogout() {
  caregiverUnlocked = false;
  localStorage.removeItem("caregiverUnlocked");
  cgInput.value = "";
  cgResponse.hidden = true;
  refreshCaregiverAuth();
  caregiverPin.focus();
}

let cgQuietTimer = null;
function cgQuiet(text) {
  cgStatus.textContent = text;
  cgStatus.classList.add("show");
  clearTimeout(cgQuietTimer);
  cgQuietTimer = setTimeout(() => { cgStatus.classList.remove("show"); cgStatus.textContent = ""; }, 4000);
}

function caregiverSend() {
  if (!caregiverUnlocked) {
    caregiverAuthStatus.textContent = "Enter the caregiver PIN first.";
    caregiverAuthStatus.classList.add("show");
    caregiverPin.focus();
    return;
  }

  const text = cgInput.value.trim();
  if (!text) { cgQuiet("Please type a memory first."); cgInput.focus(); return; }
  cgInput.value = "";
  cgResponse.hidden = true;
  cgQuiet("Sending…");
  askBackend(text);
}

function addReminder() {
  if (!caregiverUnlocked) {
    caregiverAuthStatus.textContent = "Enter the caregiver PIN first.";
    caregiverAuthStatus.classList.add("show");
    caregiverPin.focus();
    return;
  }

  const text = reminderInput.value.trim();
  if (!text) { cgQuiet("Please type a reminder first."); reminderInput.focus(); return; }
  reminderInput.value = "";
  cgResponse.hidden = true;
  cgQuiet("Sending reminder...");
  askBackend(text);
}

cgSendBtn.addEventListener("click", caregiverSend);
cgInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); caregiverSend(); }
});
addReminderBtn.addEventListener("click", addReminder);
viewRemindersBtn.addEventListener("click", () => askBackend("What are my reminders?"));
reminderInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); addReminder(); }
});
caregiverLoginBtn.addEventListener("click", caregiverLogin);
caregiverLogoutBtn.addEventListener("click", caregiverLogout);
caregiverPin.addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); caregiverLogin(); }
});

document.querySelectorAll(".example").forEach((btn) => {
  btn.addEventListener("click", () => {
    cgInput.value = btn.dataset.fill;
    cgInput.focus();
  });
});

/* ============================================================
   Mode switching
   ============================================================ */
function setMode(next) {
  mode = next;
  const patient = next === "patient";

  // Leaving patient mode should stop any listening / speaking.
  if (!patient) { stopSession(); stopSpeaking(); }

  modePatient.classList.toggle("is-active", patient);
  modeCaregiver.classList.toggle("is-active", !patient);
  modePatient.setAttribute("aria-pressed", String(patient));
  modeCaregiver.setAttribute("aria-pressed", String(!patient));
  modeSwitch.classList.toggle("caregiver", !patient);

  patientPanel.hidden = !patient;
  caregiverPanel.hidden = patient;
  if (!patient) refreshCaregiverAuth();
}

modePatient.addEventListener("click", () => setMode("patient"));
modeCaregiver.addEventListener("click", () => setMode("caregiver"));

/* Nudge browsers to load synthesis voices early. */
if ("speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
}

/* Start in a calm, ready state. */
refreshCaregiverAuth();
setState("ready");
