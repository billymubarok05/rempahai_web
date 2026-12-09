document.addEventListener("DOMContentLoaded", () => {
  const menuButton = document.getElementById("mobileMenu");
  const nav = document.getElementById("mainNav");
  if (menuButton && nav) menuButton.addEventListener("click", () => nav.classList.toggle("open"));

  document.querySelectorAll(".favorite-form").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      // Standard form submission remains available without JavaScript.
      const button = form.querySelector("button");
      if (!button) return;
      event.preventDefault();
      try {
        const response = await fetch(form.action, {
          method: "POST",
          headers: {"X-Requested-With": "XMLHttpRequest"}
        });
        if (!response.ok) throw new Error("Request failed");
        const result = await response.json();
        button.classList.toggle("saved", result.saved);
        button.textContent = result.saved ? "♥" : "♡";
      } catch (_) {
        form.submit();
      }
    });
  });

  document.querySelectorAll(".flash").forEach((message) => {
    window.setTimeout(() => message.classList.add("fade-out"), 4200);
  });
});