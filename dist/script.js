const yearElement = document.getElementById("year");
if (yearElement) {
  const startYear = 2026;
  const currentYear = new Date().getFullYear();
  yearElement.textContent =
    currentYear > startYear ? `${startYear}–${currentYear}` : String(startYear);
}

const heroTitle = document.querySelector(".hero-copy h1");
if (heroTitle) {
  const heroTitleLines = [...heroTitle.querySelectorAll(".hero-title-line")];
  const mobileLayout = window.matchMedia("(max-width: 760px)");
  let fittedTitleWidth;

  function fitMobileHeroTitle(force = false) {
    if (!mobileLayout.matches) {
      heroTitle.style.removeProperty("font-size");
      fittedTitleWidth = undefined;
      return;
    }

    const width = heroTitle.clientWidth;
    if (!width || (!force && width === fittedTitleWidth)) return;

    // Each line has its intrinsic text width, independent of the heading box.
    const textWidth = Math.max(...heroTitleLines.map(line => line.getBoundingClientRect().width));
    const currentSize = parseFloat(window.getComputedStyle(heroTitle).fontSize);
    if (!Number.isFinite(textWidth) || textWidth <= 0 || !Number.isFinite(currentSize)) return;

    // Fit the longest line, with a small rounding margin and a size ceiling.
    const fontSize = Math.min(currentSize * ((width - 2) / textWidth), width / 10);
    heroTitle.style.fontSize = `${Math.floor(fontSize * 100) / 100}px`;
    fittedTitleWidth = width;
  }

  fitMobileHeroTitle();
  window.addEventListener("resize", () => fitMobileHeroTitle());
  window.addEventListener("pageshow", () => fitMobileHeroTitle(true));
  document.fonts?.ready.then(() => fitMobileHeroTitle(true));
}

const rssFeedButton = document.getElementById("copy-rss-feed");
if (rssFeedButton) {
  const podcastFeedUrl = "https://anchor.fm/s/116db53dc/podcast/rss";

  async function copyRssFeedUrl(event) {
    event.preventDefault();

    try {
      await navigator.clipboard.writeText(podcastFeedUrl);
      rssFeedButton.classList.add("is-copied");
      rssFeedButton.setAttribute("aria-label", "RSS feed URL copied");

      window.setTimeout(() => {
        rssFeedButton.classList.remove("is-copied");
        rssFeedButton.setAttribute("aria-label", "Copy RSS feed URL");
      }, 1800);
    } catch (error) {
      console.error("Could not copy RSS feed URL:", error);
      window.prompt("Copy this RSS feed URL:", podcastFeedUrl);
    }
  }

  rssFeedButton.addEventListener("click", copyRssFeedUrl);
}
