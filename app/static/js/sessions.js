import { api } from "/static/js/api.js";
import { confirmDialog } from "/static/js/confirm.js";
import { clearMessages, hideErrorBanner, renderMessages, showErrorBanner } from "/static/js/ui.js";

const sessionListEl = document.querySelector("#session-list");
const sessionEmptyEl = document.querySelector("#session-empty");
const newSessionBtn = document.querySelector("#new-session-btn");
const sessionTitleEl = document.querySelector("#current-session-title");

let sessions = [];
let activeSessionId = null;
let onSessionSelectedCallback = null;
let onMessagesLoadedCallback = null;

function isAuthViewVisible() {
  return !document.querySelector("#auth-view")?.classList.contains("hidden");
}

export function getActiveSessionId() {
  return activeSessionId;
}

function renderSessionList() {
  sessionListEl.innerHTML = "";

  if (sessions.length === 0) {
    sessionEmptyEl.classList.remove("hidden");
    sessionTitleEl.textContent = "새 대화";
    return;
  }

  sessionEmptyEl.classList.add("hidden");
  const fragment = document.createDocumentFragment();

  for (const session of sessions) {
    const li = document.createElement("li");
    li.className = "session-item";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `session-item-btn${session.id === activeSessionId ? " is-active" : ""}`;
    btn.textContent = session.title || `대화 #${session.id}`;
    btn.title = session.title || `대화 #${session.id}`;
    btn.dataset.sessionId = String(session.id);

    btn.addEventListener("click", () => {
      selectSession(session.id);
    });

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.className = "session-delete-btn";
    deleteBtn.textContent = "×";
    deleteBtn.setAttribute("aria-label", `${btn.title} 대화 삭제`);
    deleteBtn.title = "대화 삭제";
    deleteBtn.addEventListener("click", () => {
      deleteSession(session.id);
    });

    li.append(btn, deleteBtn);
    fragment.appendChild(li);
  }

  sessionListEl.appendChild(fragment);
}

export async function selectSession(sessionId) {
  hideErrorBanner();
  activeSessionId = sessionId;

  const target = sessions.find((s) => s.id === sessionId);
  sessionTitleEl.textContent = target?.title || `대화 #${sessionId}`;
  renderSessionList();
  onSessionSelectedCallback?.();

  try {
    const messages = await api.listMessages(sessionId);
    if (activeSessionId === sessionId) {
      renderMessages(messages);
      onMessagesLoadedCallback?.(sessionId);
    }
  } catch (error) {
    if (activeSessionId !== sessionId) return;
    if (error.status === 401 && isAuthViewVisible()) return;
    clearMessages();
    const suffix = error.code ? ` (${error.code})` : "";
    showErrorBanner(`대화 기록을 불러오지 못했습니다: ${error.message}${suffix}`);
  }
}

async function deleteSession(sessionId) {
  const target = sessions.find((s) => s.id === sessionId);
  const name = target?.title || `대화 #${sessionId}`;
  const confirmed = await confirmDialog({
    title: "대화를 삭제할까요?",
    message: `"${name}" 대화가 목록에서 사라져요.`,
    confirmText: "삭제",
  });
  if (!confirmed) return;

  hideErrorBanner();
  try {
    await api.deleteSession(sessionId);
  } catch (error) {
    // 이미 지워진 대화(404)는 화면에서도 치워 준다. 그 밖의 오류는 안내만 한다.
    if (error.status === 401 && isAuthViewVisible()) return;
    if (error.status !== 404) {
      const suffix = error.code ? ` (${error.code})` : "";
      showErrorBanner(`대화를 삭제하지 못했습니다: ${error.message}${suffix}`);
      return;
    }
  }

  sessions = sessions.filter((s) => s.id !== sessionId);
  if (activeSessionId !== sessionId) {
    renderSessionList();
    return;
  }
  if (sessions.length > 0) {
    await selectSession(sessions[0].id);
  } else {
    activeSessionId = null;
    renderSessionList();
    clearMessages();
  }
}

export async function createNewSession() {
  hideErrorBanner();
  newSessionBtn.disabled = true;

  try {
    const created = await api.createSession();
    sessions = [created, ...sessions.filter((s) => s.id !== created.id)];
    activeSessionId = created.id;
    sessionTitleEl.textContent = created.title || "새 대화";
    renderSessionList();
    clearMessages();
    onSessionSelectedCallback?.();
    return created;
  } catch (error) {
    if (error.status === 401 && isAuthViewVisible()) return null;
    const suffix = error.code ? ` (${error.code})` : "";
    showErrorBanner(`새 대화를 생성하지 못했습니다: ${error.message}${suffix}`);
    return null;
  } finally {
    newSessionBtn.disabled = false;
  }
}

export async function loadSessions() {
  hideErrorBanner();
  try {
    const list = await api.listSessions();
    sessions = Array.isArray(list) ? list : [];

    if (sessions.length > 0) {
      await selectSession(sessions[0].id);
    } else {
      activeSessionId = null;
      renderSessionList();
      clearMessages();
    }
  } catch (error) {
    sessions = [];
    activeSessionId = null;
    renderSessionList();
    clearMessages();
    if (error.status === 401 && isAuthViewVisible()) return;
    const suffix = error.code ? ` (${error.code})` : "";
    showErrorBanner(`대화 목록을 불러오지 못했습니다: ${error.message}${suffix}`);
  }
}

export async function ensureActiveSession() {
  if (activeSessionId !== null) {
    return activeSessionId;
  }
  const created = await createNewSession();
  return created ? created.id : null;
}

export function updateSessionTitleIfDefault(sessionId, questionText) {
  const session = sessions.find((s) => s.id === sessionId);
  if (!session) return;
  if (session.title && session.title !== "새 대화") return;

  const trimmed = questionText.trim();
  const nextTitle = trimmed.length > 24 ? `${trimmed.slice(0, 24)}…` : trimmed;
  session.title = nextTitle || "새 대화";
  if (activeSessionId === sessionId) {
    sessionTitleEl.textContent = session.title;
  }
  renderSessionList();
}

export function resetSessions() {
  sessions = [];
  activeSessionId = null;
  renderSessionList();
  clearMessages();
}

export function initSessions({ onSessionSelected, onMessagesLoaded } = {}) {
  onSessionSelectedCallback = onSessionSelected || null;
  onMessagesLoadedCallback = onMessagesLoaded || null;
  newSessionBtn.addEventListener("click", () => {
    createNewSession();
  });
}
