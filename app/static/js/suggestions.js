// 빈 화면에 보여 줄 추천 질문. 새 대화를 열 때마다 무작위로 6개를 뽑는다. 라벨은 한 줄에 들어가게 짧게 쓴다.
const SUGGESTIONS = [
  { label: "JWT가 뭐야?", prompt: "JWT가 뭐야?" },
  { label: "PR이 뭐야?", prompt: "PR(Pull Request)이 뭐야?" },
  { label: "REST와 라우팅 차이", prompt: "REST API와 라우팅 차이가 뭐야?" },
  { label: "ORM은 왜 써?", prompt: "SQLite랑 ORM은 왜 써?" },
  { label: "fetch와 pull 차이", prompt: "git fetch랑 git pull은 뭐가 달라?" },
  { label: "머지 충돌이 뭐야?", prompt: "머지 충돌이 뭐야?" },
  { label: "인증과 인가 차이", prompt: "인증과 인가는 뭐가 달라?" },
  { label: "비밀번호 해싱?", prompt: "비밀번호 해싱이 뭐야?" },
  { label: ".env는 왜 쓰는 거야?", prompt: ".env 파일은 왜 쓰는 거야?" },
  { label: ".gitignore가 뭐야?", prompt: ".gitignore가 뭐야?" },
  { label: "HTTP 상태 코드?", prompt: "HTTP 상태 코드는 뭐고 어떻게 읽어?" },
  { label: "JSON이 뭐야?", prompt: "JSON이 뭐야?" },
  { label: "FastAPI가 뭐야?", prompt: "FastAPI가 뭐야?" },
  { label: "비동기 처리?", prompt: "비동기 처리가 뭐야?" },
  { label: "ERD가 뭐야?", prompt: "ERD가 뭐야?" },
  { label: "SQL과 DB 차이", prompt: "SQL과 데이터베이스는 뭐가 달라?" },
  { label: "타임아웃이 뭐야?", prompt: "타임아웃이 뭐야?" },
  { label: "시스템 프롬프트?", prompt: "시스템 프롬프트가 뭐야?" },
  { label: "LLM이 뭐야?", prompt: "LLM이 뭐야?" },
  { label: "코드 리뷰는 왜 해?", prompt: "코드 리뷰는 왜 해?" },
  { label: "브랜치는 왜 나눠?", prompt: "브랜치는 왜 나눠서 작업해?" },
  { label: "입력값 검증은 왜?", prompt: "입력값 검증은 왜 필요해?" },
  { label: "useEffect가 뭐야?", prompt: "useEffect가 뭐야?" },
  { label: "Flexbox와 Grid 차이", prompt: "Flexbox와 CSS Grid는 뭐가 달라?" },
  { label: "reset과 revert 차이", prompt: "git reset이랑 git revert는 뭐가 달라?" },
  { label: "git stash는 언제 써?", prompt: "git stash는 언제 써?" },
  { label: "VPC와 서브넷?", prompt: "VPC와 서브넷은 어떤 관계야?" },
  { label: "보안 그룹이 뭐야?", prompt: "보안 그룹이 뭐야?" },
  { label: "Docker가 뭐야?", prompt: "Docker가 뭐야?" },
  { label: "데드락이 뭐야?", prompt: "데드락이 뭐야?" },
  { label: "메모리 누수란?", prompt: "메모리 누수가 뭐야?" },
  { label: "토큰이 뭐야?", prompt: "LLM에서 토큰이 뭐야?" },
  { label: "RAG가 뭐야?", prompt: "RAG가 뭐야?" },
  { label: "세션과 JWT 차이", prompt: "로그인 세션과 JWT는 뭐가 달라?" },
  { label: "외래키가 뭐야?", prompt: "외래키(FK)가 뭐야?" },
  { label: "캐시는 왜 써?", prompt: "캐시(Cache)는 왜 써?" },
  { label: "스택과 큐 차이", prompt: "스택이랑 큐는 뭐가 달라?" },
  { label: "해시맵이 뭐야?", prompt: "해시맵(Hash Map)이 뭐야?" },
  { label: "시간 복잡도란?", prompt: "시간 복잡도가 뭐야?" },
  { label: "CORS가 뭐야?", prompt: "CORS가 뭐야?" },
  { label: "가상환경은 왜?", prompt: "파이썬 가상환경은 왜 써?" },
  { label: "CI/CD가 뭐야?", prompt: "CI/CD가 뭐야?" },
];

const CHIP_COUNT = 6; // 3개씩 두 줄로 보여 준다.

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
