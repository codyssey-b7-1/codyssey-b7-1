import { api } from "/static/js/api.js";
import { ensureActiveSession, getActiveSessionId, updateSessionTitleIfDefault } from "/static/js/sessions.js";
import {
  appendLoadingBubble,
  appendMessageBubble,
  hideErrorBanner,
  removeLoadingBubble,
  showErrorBanner,
} from "/static/js/ui.js";

const MAX_QUESTION_LENGTH = 500;
const WARN_QUESTION_LENGTH = 450;

const chatForm = document.querySelector("#chat-form");
const questionInput = document.querySelector("#question");
const sendBtn = document.querySelector("#send-btn");
const charCountEl = document.querySelector("#char-count");
const promptChipsContainer = document.querySelector(".prompt-chips");

let isSending = false;

function resizeTextarea() {
  questionInput.style.height = "auto";
  questionInput.style.height = `${Math.min(questionInput.scrollHeight, 160)}px`;
}

function updateCharCount() {
  const len = questionInput.value.length;
  charCountEl.textContent = `${len} / ${MAX_QUESTION_LENGTH}`;
  charCountEl.classList.toggle("is-warning", len >= WARN_QUESTION_LENGTH);
}

function setSendingState(sending) {
  isSending = sending;
  sendBtn.disabled = sending;
  questionInput.disabled = sending;
  sendBtn.textContent = sending ? "전송 중..." : "보내기";
}

function validateQuestion(raw) {
  const trimmed = raw.trim();
  if (!trimmed) {
    return "질문을 입력해 주세요.";
  }
  if (trimmed.length > MAX_QUESTION_LENGTH) {
    return `질문은 ${MAX_QUESTION_LENGTH}자 이하로 입력해 주세요.`;
  }
  return null;
}

function formatChatError(error) {
  if (error.code === "AI_TIMEOUT") {
    return `현재 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요. (error: ${error.code})`;
  }
  if (error.code === "AI_ERROR") {
    return `AI 응답 생성에 실패했습니다. 잠시 후 다시 시도해 주세요. (error: ${error.code})`;
  }
  if (error.code) {
    return `${error.message} (error: ${error.code})`;
  }
  return error.message || "메시지를 전송하지 못했습니다.";
}

function isAuthViewVisible() {
  return !document.querySelector("#auth-view")?.classList.contains("hidden");
}

async function handleSubmit(event) {
  event.preventDefault();
  if (isSending) return;

  hideErrorBanner();
  const rawQuestion = questionInput.value;
  const validationError = validateQuestion(rawQuestion);
  if (validationError) {
    showErrorBanner(validationError);
    questionInput.focus();
    return;
  }

  const question = rawQuestion.trim();
  setSendingState(true);

  const sessionId = await ensureActiveSession();
  if (sessionId === null) {
    setSendingState(false);
    return;
  }

  questionInput.value = "";
  resizeTextarea();
  updateCharCount();

  appendMessageBubble({
    role: "user",
    text: question,
    createdAt: new Date().toISOString(),
  });
  appendLoadingBubble();

  try {
    const data = await api.sendMessage(sessionId, question);
    updateSessionTitleIfDefault(sessionId, question);
    if (getActiveSessionId() === sessionId) {
      removeLoadingBubble();
      appendMessageBubble({
        role: "ai",
        text: data.answer,
        createdAt: data.created_at,
      });
    }
  } catch (error) {
    const isSameSession = getActiveSessionId() === sessionId;
    if (isSameSession) {
      removeLoadingBubble();
    }
    const redirectedToAuth = error.status === 401 && isAuthViewVisible();
    if (!redirectedToAuth) {
      const errorText = formatChatError(error);
      if (isSameSession) {
        appendMessageBubble({
          role: "ai",
          text: errorText,
          createdAt: new Date().toISOString(),
          isError: true,
        });
        questionInput.value = question;
        resizeTextarea();
        updateCharCount();
      }
      showErrorBanner(errorText);
    }
  } finally {
    setSendingState(false);
    if (!isAuthViewVisible()) {
      questionInput.focus();
    }
  }
}

export function initChat() {
  updateCharCount();

  questionInput.addEventListener("input", () => {
    resizeTextarea();
    updateCharCount();
  });

  questionInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      chatForm.requestSubmit();
    }
  });

  // 추천 질문 버튼은 새 대화마다 다시 만들어지므로 부모에서 클릭을 받는다.
  promptChipsContainer?.addEventListener("click", (event) => {
    const chip = event.target.closest(".prompt-chip");
    if (!chip) return;
    questionInput.value = chip.dataset.prompt || "";
    resizeTextarea();
    updateCharCount();
    questionInput.focus();
  });

  chatForm.addEventListener("submit", handleSubmit);
}
