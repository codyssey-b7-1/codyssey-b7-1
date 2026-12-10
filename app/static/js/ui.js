import { renderPromptChips } from "./suggestions.js";

const errorBanner = document.querySelector("#error-banner");
const errorBannerText = document.querySelector("#error-banner-text");
const errorBannerClose = document.querySelector("#error-banner-close");
const chatMessages = document.querySelector("#chat-messages");
const emptyState = document.querySelector("#empty-state");
const messageList = document.querySelector("#message-list");

renderPromptChips();

export function initErrorBanner() {
  errorBannerClose?.addEventListener("click", hideErrorBanner);
}

export function showErrorBanner(message) {
  if (!errorBanner || !errorBannerText) return;
  errorBannerText.textContent = message;
  errorBanner.classList.remove("hidden");
}

export function hideErrorBanner() {
  if (!errorBanner || !errorBannerText) return;
  errorBannerText.textContent = "";
  errorBanner.classList.add("hidden");
}

export function formatTimestamp(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleString("ko-KR", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function scrollToBottom() {
  if (!chatMessages) return;
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function copyToClipboard(text) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const helper = document.createElement("textarea");
  helper.value = text;
  helper.style.position = "fixed";
  helper.style.opacity = "0";
  document.body.appendChild(helper);
  helper.select();
  document.execCommand("copy");
  helper.remove();
}

// AI 답변은 일반 텍스트로 받는다. 단계 제목(①~④)과 목록만 줄 단위로 꾸미고,
// 모든 글자는 textContent로 넣어 HTML로 해석되지 않게 한다.
const STEP_NUMBERS = "①②③④⑤";
const STEP_HEADING = /^[①②③④⑤]/;
const MAX_HEADING_LENGTH = 30;
const BULLET_PREFIX = /^[-*•]\s+/;

// 모델이 단계 제목을 "① 한 줄 뜻", "한 줄 뜻", "1. 한 줄 뜻:", "**한 줄 뜻**", "[1] 한 줄 뜻: 내용" 등
// 여러 모양으로 쓰므로, 제목 이름(한 줄 뜻 등)으로 알아보고 같은 모양으로 맞춰 보여 준다.
const STEP_LABELS = ["한 줄 뜻", "일상 비유", "미션에서 쓰이는 상황", "헷갈리는 용어"];
const STEP_LINE = new RegExp(
  "^(?:#{1,6}\\s*)?(?:\\*\\*|__)?\\s*(?:[①②③④⑤]|\\[\\d\\]|\\d[.)])?\\s*" +
    `(${STEP_LABELS.join("|")})` +
    "([^:：\\n]{0,30}?)(?:\\*\\*|__)?\\s*(?:[:：]\\s*(.*))?$"
);

function stripInlineMarkdown(text) {
  return text.replace(/\*\*(.+?)\*\*/g, "$1").replace(/^#{1,6}\s+/, "");
}

function splitStepHeading(line) {
  const matched = STEP_LINE.exec(line);
  if (matched) {
    const [, label, suffix, body = ""] = matched;
    // 제목 뒤에 콜론 없이 문장이 이어지면(예: "일상 비유처럼 ...") 제목이 아니라 본문이다.
    if (!body && suffix.trim().length > 0 && !suffix.trim().startsWith("(")) return null;
    return { number: STEP_LABELS.indexOf(label) + 1, title: `${label}${suffix}`.trim(), body: body.trim() };
  }
  // 알려진 제목이 아니어도 ①~⑤로 시작하는 짧은 줄은 제목으로 본다. (모델이 만든 소제목)
  if (STEP_HEADING.test(line)) {
    const colon = line.search(/[:：]/);
    if (colon !== -1 && colon <= MAX_HEADING_LENGTH) {
      return { number: STEP_NUMBERS.indexOf(line[0]) + 1, title: line.slice(1, colon).trim(), body: line.slice(colon + 1).trim() };
    }
    if (line.length <= MAX_HEADING_LENGTH) {
      return { number: STEP_NUMBERS.indexOf(line[0]) + 1, title: line.slice(1).trim(), body: "" };
    }
  }
  return null;
}

// "왜 같이 쓰는지: ..."처럼 모델이 제목 규칙과 다른 이름을 붙여도 앞부분을 강조해 구조가 보이게 한다.
const LABEL_LINE = /^([^:：\s][^:：]{0,14}?)[:：]\s+(\S.*)$/;

function appendLine(bubble, className, text, { prefix = "", labeled = false } = {}) {
  const el = document.createElement("div");
  if (className) el.className = className;
  const matched = labeled ? LABEL_LINE.exec(text) : null;
  if (matched) {
    const label = document.createElement("span");
    label.className = "message-label";
    label.textContent = `${matched[1]}:`;
    el.append(prefix, label, ` ${matched[2]}`);
  } else {
    el.textContent = `${prefix}${text}`;
  }
  bubble.appendChild(el);
}

function renderAnswerText(bubble, text) {
  bubble.classList.add("is-rich");
  for (const rawLine of text.split("\n")) {
    const line = stripInlineMarkdown(rawLine.trim());
    const step = splitStepHeading(line);
    if (!line) {
      appendLine(bubble, "message-gap", "");
    } else if (step) {
      // 픽셀 글꼴에서는 ①~④가 작게 뭉개져 [1]~[4]로 바꿔 보여 준다. 복사에는 원문이 쓰인다.
      appendLine(bubble, "message-heading", `[${step.number}] ${step.title}`);
      if (step.body) appendLine(bubble, "", step.body);
    } else if (BULLET_PREFIX.test(line)) {
      appendLine(bubble, "message-bullet", line.replace(BULLET_PREFIX, ""), { prefix: "• ", labeled: true });
    } else {
      appendLine(bubble, "", line, { labeled: true });
    }
  }
}

export function createMessageElement({ role, text, createdAt = "", isError = false }) {
  const row = document.createElement("div");
  row.className = `message-row ${role === "user" ? "is-user" : "is-ai"}${isError ? " is-error" : ""}`;

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  if (role === "ai" && !isError) {
    renderAnswerText(bubble, text);
  } else {
    bubble.textContent = text;
  }
  row.appendChild(bubble);

  const showCopy = role === "ai" && !isError && Boolean(text);
  if (createdAt || showCopy) {
    const metaRow = document.createElement("div");
    metaRow.className = "message-meta-row";

    if (createdAt) {
      const meta = document.createElement("span");
      meta.className = "message-meta";
      meta.textContent = formatTimestamp(createdAt);
      metaRow.appendChild(meta);
    }

    if (showCopy) {
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "copy-btn";
      copyBtn.textContent = "복사";
      copyBtn.setAttribute("aria-label", "AI 응답 복사");
      copyBtn.addEventListener("click", async () => {
        try {
          await copyToClipboard(text);
          copyBtn.textContent = "복사됨";
          window.setTimeout(() => {
            copyBtn.textContent = "복사";
          }, 1500);
        } catch {
          showErrorBanner("클립보드 복사에 실패했습니다.");
        }
      });
      metaRow.appendChild(copyBtn);
    }

    row.appendChild(metaRow);
  }

  return row;
}

export function clearMessages() {
  messageList.innerHTML = "";
  renderPromptChips();
  emptyState.classList.remove("hidden");
}

export function appendMessageBubble(options) {
  emptyState.classList.add("hidden");
  const el = createMessageElement(options);
  messageList.appendChild(el);
  scrollToBottom();
  return el;
}

export function renderMessages(messages) {
  messageList.innerHTML = "";

  if (!messages || messages.length === 0) {
    renderPromptChips();
    emptyState.classList.remove("hidden");
    return;
  }

  emptyState.classList.add("hidden");
  const fragment = document.createDocumentFragment();

  for (const item of messages) {
    fragment.appendChild(
      createMessageElement({
        role: "user",
        text: item.question,
        createdAt: item.created_at,
      })
    );
    fragment.appendChild(
      createMessageElement({
        role: "ai",
        text: item.answer,
        createdAt: item.created_at,
      })
    );
  }

  messageList.appendChild(fragment);
  scrollToBottom();
}

export function appendLoadingBubble() {
  removeLoadingBubble();
  emptyState.classList.add("hidden");

  const row = document.createElement("div");
  row.id = "loading-bubble";
  row.className = "message-row is-ai";

  const bubble = document.createElement("div");
  bubble.className = "message-bubble";
  bubble.setAttribute("aria-label", "AI 응답 생성 중");
  bubble.innerHTML = '<span class="typing-dots"><span></span><span></span><span></span></span>';

  row.appendChild(bubble);
  messageList.appendChild(row);
  scrollToBottom();
  return row;
}

export function removeLoadingBubble() {
  document.querySelector("#loading-bubble")?.remove();
}
