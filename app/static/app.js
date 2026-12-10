import { getToken, getUserEmail, setUnauthorizedHandler } from "/static/js/api.js";
import { clearAuthAlert, initAuth, showAuthAlert } from "/static/js/auth.js";
import { initChat, restorePendingMessage, syncSendingState } from "/static/js/chat.js";
import { initSessions, loadSessions, resetSessions } from "/static/js/sessions.js";
import { initTheme } from "/static/js/theme.js";
import { typeText } from "/static/js/typing.js";
import { hideErrorBanner, initErrorBanner } from "/static/js/ui.js";

const authView = document.querySelector("#auth-view");
const appView = document.querySelector("#app-view");
const currentUserEmail = document.querySelector("#current-user-email");
const currentUserAvatar = document.querySelector("#current-user-avatar");

const sidebar = document.querySelector("#sidebar");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const sidebarToggleBtn = document.querySelector("#sidebar-toggle-btn");
const sidebarCloseBtn = document.querySelector("#sidebar-close-btn");

function openSidebar() {
  sidebar.classList.add("is-open");
  sidebarBackdrop.classList.remove("hidden");
}

function closeSidebar() {
  sidebar.classList.remove("is-open");
  sidebarBackdrop.classList.add("hidden");
}

function showAuthView(message = "") {
  appView.classList.add("hidden");
  authView.classList.remove("hidden");
  closeSidebar();
  hideErrorBanner();
  resetSessions();
  if (message) {
    showAuthAlert(message, "error");
  } else {
    clearAuthAlert();
  }
  typeText(document.querySelector("#brand-subtitle"));
  document.querySelector("#auth-email")?.focus();
}

function showAppView({ email = "" } = {}) {
  authView.classList.add("hidden");
  appView.classList.remove("hidden");
  const shownEmail = email || getUserEmail() || "로그인 사용자";
  currentUserEmail.textContent = shownEmail;
  currentUserEmail.title = shownEmail;
  currentUserAvatar.textContent = Array.from(shownEmail)[0].toUpperCase();
  loadSessions();
  typeText(document.querySelector("#empty-title"));
  document.querySelector("#question")?.focus();
}

function initLayout() {
  sidebarToggleBtn?.addEventListener("click", openSidebar);
  sidebarCloseBtn?.addEventListener("click", closeSidebar);
  sidebarBackdrop?.addEventListener("click", closeSidebar);

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (sidebar.classList.contains("is-open")) {
      closeSidebar();
    } else {
      hideErrorBanner();
    }
  });
}

function bootstrap() {
  initTheme();
  initLayout();
  initErrorBanner();
  initSessions({
    onSessionSelected: () => {
      closeSidebar();
      syncSendingState();
    },
    onMessagesLoaded: restorePendingMessage,
  });
  initChat();

  setUnauthorizedHandler((message) => {
    showAuthView(message);
  });

  initAuth({
    onAuthenticated(email) {
      showAppView({ email });
    },
    onLoggedOut() {
      showAuthView();
    },
  });

  if (getToken()) {
    showAppView({ email: getUserEmail() });
  } else {
    showAuthView();
  }
}

bootstrap();
