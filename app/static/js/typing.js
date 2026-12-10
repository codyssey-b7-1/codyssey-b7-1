// 터미널처럼 글자가 한 글자씩 나타나는 효과. 접근성을 위해 "동작 줄이기" 설정이면 바로 보여 준다.
const timers = new WeakMap();

function prefersReducedMotion() {
  return Boolean(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
}

export function typeText(el, { speed = 40 } = {}) {
  if (!el) return;
  // 처음 호출할 때 HTML에 적힌 문장을 기억해 두고, 다시 호출해도 같은 문장을 쓴다.
  if (!el.dataset.fullText) el.dataset.fullText = el.textContent.trim();
  const chars = Array.from(el.dataset.fullText);

  window.clearInterval(timers.get(el));
  if (prefersReducedMotion()) {
    el.textContent = el.dataset.fullText;
    return;
  }

  let shown = 0;
  el.textContent = "";
  const timer = window.setInterval(() => {
    shown += 1;
    el.textContent = chars.slice(0, shown).join("");
    if (shown >= chars.length) window.clearInterval(timer);
  }, speed);
  timers.set(el, timer);
}
