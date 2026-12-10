const TOKEN_KEY = "codyssey_access_token";
const EMAIL_KEY = "codyssey_user_email";

let unauthorizedHandler = null;

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getUserEmail() {
  return localStorage.getItem(EMAIL_KEY) || "";
}

export function setAuth(token, email) {
  localStorage.setItem(TOKEN_KEY, token);
  if (email) {
    localStorage.setItem(EMAIL_KEY, email);
  }
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(EMAIL_KEY);
}

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

const DEFAULT_ERROR_MESSAGES = {
  INVALID_CREDENTIALS: "이메일 또는 비밀번호가 올바르지 않습니다.",
  DUPLICATE_EMAIL: "이미 가입된 이메일입니다.",
  UNAUTHORIZED: "로그인이 필요하거나 세션이 만료되었습니다. 다시 로그인해 주세요.",
  NOT_FOUND: "요청한 대화를 찾을 수 없습니다.",
  INVALID_INPUT: "입력값을 다시 확인해 주세요.",
  AI_ERROR: "AI 응답 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.",
  AI_TIMEOUT: "현재 응답이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.",
  DB_ERROR: "대화를 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.",
};

export async function request(path, { method = "GET", body = null, auth = true } = {}) {
  const headers = {};
  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }
  if (auth) {
    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "서버에 연결할 수 없습니다. 네트워크 상태를 확인해 주세요.");
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const code = data?.error || `HTTP_${response.status}`;
    const message = data?.message || DEFAULT_ERROR_MESSAGES[code] || "요청을 처리하지 못했습니다.";

    if (response.status === 401 && auth) {
      clearAuth();
      unauthorizedHandler?.(message);
    }

    throw new ApiError(response.status, code, message);
  }

  return data;
}

export const api = {
  signup(email, password) {
    return request("/auth/signup", {
      method: "POST",
      body: { email, password },
      auth: false,
    });
  },

  login(email, password) {
    return request("/auth/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    });
  },

  listSessions() {
    return request("/chat/sessions");
  },

  createSession() {
    return request("/chat/sessions", { method: "POST" });
  },

  deleteSession(sessionId) {
    return request(`/chat/sessions/${sessionId}`, { method: "DELETE" });
  },

  listMessages(sessionId) {
    return request(`/chat/sessions/${sessionId}/messages`);
  },

  sendMessage(sessionId, question) {
    return request(`/chat/sessions/${sessionId}/messages`, {
      method: "POST",
      body: { question },
    });
  },
};
