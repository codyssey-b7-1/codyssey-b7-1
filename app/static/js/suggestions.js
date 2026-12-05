// 빈 화면에 보여 줄 추천 질문. 새 대화를 열 때마다 무작위로 4개를 뽑는다.
const SUGGESTIONS = [
  { label: "JWT가 뭐야?", prompt: "JWT가 뭐야?" },
  { label: "PR(Pull Request)이 뭐야?", prompt: "PR(Pull Request)이 뭐야?" },
  { label: "REST API와 라우팅 차이", prompt: "REST API와 라우팅 차이가 뭐야?" },
  { label: "SQLite랑 ORM은 왜 써?", prompt: "SQLite랑 ORM은 왜 써?" },
  { label: "git fetch랑 pull 차이", prompt: "git fetch랑 git pull은 뭐가 달라?" },
  { label: "머지 충돌이 뭐야?", prompt: "머지 충돌이 뭐야?" },
  { label: "인증과 인가 차이", prompt: "인증과 인가는 뭐가 달라?" },
  { label: "비밀번호 해싱이 뭐야?", prompt: "비밀번호 해싱이 뭐야?" },
  { label: ".env는 왜 쓰는 거야?", prompt: ".env 파일은 왜 쓰는 거야?" },
  { label: ".gitignore가 뭐야?", prompt: ".gitignore가 뭐야?" },
  { label: "HTTP 상태 코드가 뭐야?", prompt: "HTTP 상태 코드는 뭐고 어떻게 읽어?" },
  { label: "JSON이 뭐야?", prompt: "JSON이 뭐야?" },
  { label: "FastAPI가 뭐야?", prompt: "FastAPI가 뭐야?" },
  { label: "비동기 처리가 뭐야?", prompt: "비동기 처리가 뭐야?" },
  { label: "ERD가 뭐야?", prompt: "ERD가 뭐야?" },
  { label: "SQL과 DB 차이", prompt: "SQL과 데이터베이스는 뭐가 달라?" },
  { label: "타임아웃이 뭐야?", prompt: "타임아웃이 뭐야?" },
  { label: "시스템 프롬프트가 뭐야?", prompt: "시스템 프롬프트가 뭐야?" },
  { label: "LLM이 뭐야?", prompt: "LLM이 뭐야?" },
  { label: "코드 리뷰는 왜 해?", prompt: "코드 리뷰는 왜 해?" },
  { label: "브랜치는 왜 나눠?", prompt: "브랜치는 왜 나눠서 작업해?" },
  { label: "입력값 검증이 뭐야?", prompt: "입력값 검증은 왜 필요해?" },
];

const CHIP_COUNT = 4;

function pickRandom(items, count) {
  const pool = [...items];
  for (let i = pool.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  return pool.slice(0, count);
}

export function renderPromptChips() {
  const container = document.querySelector(".prompt-chips");
  if (!container) return;
  container.replaceChildren(
    ...pickRandom(SUGGESTIONS, CHIP_COUNT).map(({ label, prompt }) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "prompt-chip";
      chip.dataset.prompt = prompt;
      chip.textContent = label;
      return chip;
    })
  );
}
