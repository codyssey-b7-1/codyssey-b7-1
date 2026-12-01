import { getToken, getUserEmail, setUnauthorizedHandler } from "/static/js/api.js";
import { clearAuthAlert, initAuth, showAuthAlert } from "/static/js/auth.js";
import { initChat } from "/static/js/chat.js";
import { initSessions, loadSessions, resetSessions } from "/static/js/sessions.js";
import { initTheme } from "/static/js/theme.js";
import { hideErrorBanner, initErrorBanner } from "/static/js/ui.js";

const authView = document.querySelector("#auth-view");
const appView = document.querySelector("#app-view");
const currentUserEmail = document.querySelector("#current-user-email");
const previewBadge = document.querySelector("#preview-badge");

const sidebar = document.querySelector("#sidebar");
const sidebarBackdrop = document.querySelector("#sidebar-backdrop");
const sidebarToggleBtn = document.querySelector("#sidebar-toggle-btn");
const sidebarCloseBtn = document.querySelector("#sidebar-close-btn");

function isPreviewMode() {
  return new URLSearchParams(window.location.search).get("preview") === "1";
}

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
  document.querySelector("#auth-email")?.focus();
}

function showAppView({ email = "", preview = false } = {}) {
  authView.classList.add("hidden");
  appView.classList.remove("hidden");
  previewBadge.classList.toggle("hidden", !preview);
  currentUserEmail.textContent = preview ? "preview@codyssey.local" : (email || getUserEmail() || "로그인 사용자");
  loadSessions();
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
  initSessions({ onSessionSelected: closeSidebar });
  initChat();

  setUnauthorizedHandler((message) => {
    if (!isPreviewMode()) {
      showAuthView(message);
    }
  });

  initAuth({
    onAuthenticated(email) {
      showAppView({ email });
    },
    onLoggedOut() {
      showAuthView();
    },
  });

  if (isPreviewMode()) {
    showAppView({ preview: true });
    return;
  }

  if (getToken()) {
    showAppView({ email: getUserEmail() });
  } else {
    showAuthView();
  }
}

bootstrap();
