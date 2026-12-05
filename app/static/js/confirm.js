// 브라우저 기본 confirm() 대신 서비스 분위기에 맞는 확인 창을 띄운다.
// <dialog>의 showModal()이 포커스 가두기, Esc 닫기, 뒷배경 처리를 해 준다.
const dialog = document.querySelector("#confirm-dialog");
const titleEl = document.querySelector("#confirm-title");
const messageEl = document.querySelector("#confirm-message");
const okBtn = document.querySelector("#confirm-ok-btn");
const cancelBtn = document.querySelector("#confirm-cancel-btn");

export function confirmDialog({ title, message = "", confirmText = "확인" }) {
  // <dialog>를 지원하지 않는 아주 오래된 브라우저에서는 기본 확인 창으로 대신한다.
  if (!dialog || typeof dialog.showModal !== "function") {
    return Promise.resolve(window.confirm(title));
  }

  titleEl.textContent = title;
  messageEl.textContent = message;
  messageEl.hidden = !message;
  okBtn.textContent = confirmText;

  return new Promise((resolve) => {
    const finish = (result) => {
      okBtn.removeEventListener("click", onOk);
      cancelBtn.removeEventListener("click", onCancel);
      dialog.removeEventListener("cancel", onCancel);
      dialog.removeEventListener("click", onBackdrop);
      if (dialog.open) dialog.close();
      resolve(result);
    };
    const onOk = () => finish(true);
    const onCancel = (event) => {
      event?.preventDefault?.();
      finish(false);
    };
    // 창 바깥(뒷배경)을 누르면 취소로 본다.
    const onBackdrop = (event) => {
      if (event.target === dialog) finish(false);
    };

    okBtn.addEventListener("click", onOk);
    cancelBtn.addEventListener("click", onCancel);
    dialog.addEventListener("cancel", onCancel);
    dialog.addEventListener("click", onBackdrop);
    dialog.showModal();
    cancelBtn.focus(); // 실수로 Enter를 눌러도 삭제되지 않도록 취소에 먼저 포커스를 둔다.
  });
}
