import { initTheme } from "/static/js/theme.js";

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

function initLayout() {
  sidebarToggleBtn?.addEventListener("click", openSidebar);
  sidebarCloseBtn?.addEventListener("click", closeSidebar);
  sidebarBackdrop?.addEventListener("click", closeSidebar);

  // ?preview=1 진입 시 채팅 레이아웃 미리보기
  const params = new URLSearchParams(window.location.search);
  if (params.get("preview") === "1") {
    document.querySelector("#auth-view")?.classList.add("hidden");
    document.querySelector("#app-view")?.classList.remove("hidden");
    document.querySelector("#preview-badge")?.classList.remove("hidden");
  }
}

initTheme();
initLayout();
