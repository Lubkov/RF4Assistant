"use strict";

for (const form of document.querySelectorAll("[data-account-form]")) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector('[type="submit"]');
    const errors = form.querySelector("[data-account-errors]");
    const message = form.querySelector("[data-account-message]");
    if (button.disabled) return;
    button.disabled = true;
    errors.hidden = true;
    if (message) message.hidden = true;

    try {
      const data = new FormData(form);
      const response = await fetch(form.action, {
        method: "POST",
        body: data,
        headers: { Accept: "application/json" },
      });
      const result = await response.json();
      if (response.ok && result.ok) {
        if (form.hasAttribute("data-account-signup") && result.registration_sent) {
          form.dispatchEvent(new CustomEvent("account:registration-sent", { bubbles: true, detail: data }));
          return;
        }
        if (form.hasAttribute("data-account-resend") && result.registration_sent) {
          if (result.mail_sent) {
            message.textContent = "Письмо было повторно отправлено";
            message.hidden = false;
          } else {
            errors.textContent = "Письмо не отправлено. Если аккаунт уже создан, попробуйте войти.";
            errors.hidden = false;
          }
          return;
        }
        if (message && result.message) {
          message.textContent = result.message;
          message.hidden = false;
          return;
        }
        window.location.reload();
        return;
      }
      if (!result.errors) throw new Error("Account request failed");
      errors.textContent = Object.values(result.errors).flat().map(({ message }) => message).join(" ");
    } catch {
      errors.textContent = "Не удалось отправить форму. Обновите страницу и попробуйте ещё раз.";
    } finally {
      button.disabled = false;
    }
    errors.hidden = false;
  });
}

const accountModal = document.getElementById("account-modal");
if (accountModal) {
  const panels = [...accountModal.querySelectorAll("[data-account-panel]")];
  const title = accountModal.querySelector("[data-account-title]");

  function showPanel(mode, focus = true) {
    for (const panel of panels) {
      panel.hidden = panel.dataset.accountPanel !== mode;
      if (!panel.hidden) {
        title.textContent = panel.dataset.title;
        if (focus) panel.querySelector('[data-registration-feedback], input:not([type="hidden"])')?.focus();
      }
    }
  }

  accountModal.addEventListener("show.bs.modal", () => showPanel("login", false));
  accountModal.addEventListener("shown.bs.modal", () => {
    accountModal.querySelector('[data-account-panel="login"] input[name="identifier"]').focus();
  });
  accountModal.addEventListener("account:registration-sent", ({ detail }) => {
    const resend = accountModal.querySelector("[data-account-resend]");
    for (const name of ["username", "email"]) {
      resend.elements.namedItem(name).value = detail.get(name).trim();
    }
    accountModal.querySelector("[data-registration-email]").textContent = resend.elements.namedItem("email").value;
    for (const feedback of resend.querySelectorAll("[data-account-message], [data-account-errors]")) {
      feedback.hidden = true;
    }
    showPanel("register-sent");
  });
  for (const button of accountModal.querySelectorAll("[data-account-switch]")) {
    button.addEventListener("click", () => showPanel(button.dataset.accountSwitch));
  }
}
