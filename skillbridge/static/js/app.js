// Small progressive enhancement: prevent accidental double submission.
document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", () => {
    const submit = form.querySelector('button[type="submit"], button:not([type])');
    if (submit && !form.dataset.allowRepeat) {
      submit.dataset.originalText = submit.textContent;
      submit.disabled = true;
      submit.textContent = "Please wait…";
      window.setTimeout(() => {
        submit.disabled = false;
        submit.textContent = submit.dataset.originalText || "Submit";
      }, 4000);
    }
  });
});
