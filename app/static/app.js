// TODO(D): 로그인 토큰 첨부, 로딩 표시, 대화 목록
const form = document.querySelector("#chat-form");
const input = document.querySelector("#question");
const output = document.querySelector("#answer");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  output.textContent = "응답을 기다리는 중...";
  try {
    const response = await fetch("/chat/sessions/1/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: input.value }),
    });
    const data = await response.json();
    output.textContent = response.ok ? data.answer : `${data.message} (error: ${data.error})`;
  } catch {
    output.textContent = "서버에 연결할 수 없습니다.";
  }
});
