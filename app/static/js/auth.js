import { api, clearAuth, setAuth } from "/static/js/api.js";

const tabLogin = document.querySelector("#tab-login");
const tabSignup = document.querySelector("#tab-signup");
const authForm = document.querySelector("#auth-form");
const emailInput = document.querySelector("#auth-email");
const passwordInput = document.querySelector("#auth-password");
const submitBtn = document.querySelector("#auth-submit-btn");
const authAlert = document.querySelector("#auth-alert");
const logoutBtn = document.querySelector("#logout-btn");

let currentMode = "login";

export function showAuthAlert(message, type = "error") {
  authAlert.textContent = message;
  authAlert.classList.remove("hidden", "alert-error", "alert-success");
  authAlert.classList.add(type === "success" ? "alert-success" : "alert-error");
}

export function clearAuthAlert() {
  authAlert.textContent = "";
  authAlert.classList.add("hidden");
  authAlert.classList.remove("alert-error", "alert-success");
}

function setMode(mode) {
  currentMode = mode;
  const isSignup = mode === "signup";

  tabLogin.classList.toggle("is-active", !isSignup);
  tabLogin.setAttribute("aria-selected", String(!isSignup));
  tabSignup.classList.toggle("is-active", isSignup);
  tabSignup.setAttribute("aria-selected", String(isSignup));

  submitBtn.textContent = isSignup ? "회원가입" : "로그인";
  passwordInput.autocomplete = isSignup ? "new-password" : "current-password";
  passwordInput.placeholder = isSignup ? "8~64자 영문·숫자 포함 (한글·공백 불가)" : "비밀번호를 입력하세요";
  clearAuthAlert();
}

function validateAuthInput(email, password, mode) {
  if (!email) {
    return "이메일을 입력해 주세요.";
  }
  if (email.length < 5 || !email.includes("@")) {
    return "올바른 이메일 형식을 입력해 주세요.";
  }
  if (!password) {
    return "비밀번호를 입력해 주세요.";
  }
  if (mode === "signup") {
    if (password.length < 8 || password.length > 64) {
      return "비밀번호는 8자 이상 64자 이하로 입력해 주세요.";
    }
    if (!/^[\x21-\x7E]+$/.test(password)) {
      return "비밀번호는 영문, 숫자, 특수문자만 사용할 수 있습니다. (한글·공백 불가)";
    }
    if (!/[A-Za-z]/.test(password) || !/[0-9]/.test(password)) {
      return "비밀번호는 영문과 숫자를 각각 1개 이상 포함해 주세요.";
    }
  }
  return null;
}

export function initAuth({ onAuthenticated, onLoggedOut }) {
  tabLogin.addEventListener("click", () => setMode("login"));
  tabSignup.addEventListener("click", () => setMode("signup"));

  authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAuthAlert();

    const email = emailInput.value.trim();
    const password = passwordInput.value;
    const validationError = validateAuthInput(email, password, currentMode);
    if (validationError) {
      showAuthAlert(validationError, "error");
      return;
    }

    submitBtn.disabled = true;
    tabLogin.disabled = true;
    tabSignup.disabled = true;
    submitBtn.textContent = currentMode === "signup" ? "가입 처리 중..." : "로그인 중...";

    try {
      if (currentMode === "signup") {
        await api.signup(email, password);
        passwordInput.value = "";
        setMode("login");
        showAuthAlert("회원가입이 완료되었습니다. 로그인해 주세요.", "success");
      } else {
        const data = await api.login(email, password);
        setAuth(data.access_token, email);
        passwordInput.value = "";
        onAuthenticated(email);
      }
    } catch (error) {
      const suffix = error.code ? ` (${error.code})` : "";
      showAuthAlert(`${error.message}${suffix}`, "error");
    } finally {
      submitBtn.disabled = false;
      tabLogin.disabled = false;
      tabSignup.disabled = false;
      submitBtn.textContent = currentMode === "signup" ? "회원가입" : "로그인";
    }
  });

  logoutBtn.addEventListener("click", () => {
    clearAuth();
    setMode("login");
    onLoggedOut();
  });
}
