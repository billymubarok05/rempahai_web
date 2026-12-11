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
        const icon = button.querySelector(".fav-icon");
        if (icon) icon.textContent = result.saved ? "♥" : "♡";
        else button.textContent = result.saved ? "♥" : "♡";
      } catch (_) {
        form.submit();
      }
    });
  });

  document.querySelectorAll(".flash").forEach((message) => {
    window.setTimeout(() => message.classList.add("fade-out"), 4200);
  });

  const revealGroups = [
    {selector: ".recipe-grid, .ingredient-grid, .article-grid, .values-grid, .detail-columns, .hero-copy", variant: "", children: true},
    {selector: ".section-heading, .ingredient-band, .page-title, .search-wide, .recipe-filter-row, .alphabet-filter, .article-toolbar, .hero-art, .about-mascots", variant: "reveal-zoom"},
    {selector: ".detail-top > *, .about-copy > *", variant: "reveal-left"}
  ];
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const revealTargets = [];
  document.documentElement.classList.add("js-reveal");
  revealGroups.forEach((group) => {
    document.querySelectorAll(group.selector).forEach((el) => {
      const targets = group.children ? Array.from(el.children) : [el];
      targets.forEach((target, index) => {
        target.classList.add("reveal");
        if (group.variant) target.classList.add(group.variant);
        if (group.children) target.style.setProperty("--rd", Math.min(index * 70, 420) + "ms");
        revealTargets.push(target);
      });
    });
  });
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealTargets.forEach((el) => el.classList.add("is-visible"));
  } else {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, {threshold: 0.15, rootMargin: "0px 0px -40px 0px"});
    // Delay observing by two frames so the hidden state paints first,
    // otherwise in-viewport elements get is-visible before the first
    // paint and their transition never runs.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      revealTargets.forEach((el) => observer.observe(el));
    }));
  }

  const heroRing = document.querySelector(".hero-image-ring");
  const heroDots = document.querySelector(".hero-dots");
  if (!reduceMotion && (heroRing || heroDots)) {
    let ticking = false;
    window.addEventListener("scroll", () => {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(() => {
        const y = Math.min(window.scrollY, 700);
        if (heroRing) heroRing.style.translate = "0 " + (y * 0.06) + "px";
        if (heroDots) heroDots.style.translate = "0 " + (-y * 0.04) + "px";
        ticking = false;
      });
    }, {passive: true});
  }
});