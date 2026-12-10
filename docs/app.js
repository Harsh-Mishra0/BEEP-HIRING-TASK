(() => {
  "use strict";

  const FEED_URL = "./jobs.json";

  const els = {
    searchInput: document.getElementById("search-input"),
    clearSearchBtn: document.getElementById("clear-search-btn"),
    citySelect: document.getElementById("city-filter"),
    resetFiltersBtn: document.getElementById("reset-filters-btn"),
    resultsCount: document.getElementById("results-count"),
    loadingState: document.getElementById("loading-state"),
    errorState: document.getElementById("error-state"),
    errorMessage: document.getElementById("error-message"),
    fileProtocolHint: document.getElementById("file-protocol-hint"),
    retryBtn: document.getElementById("retry-btn"),
    emptyState: document.getElementById("empty-state"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
    jobsList: document.getElementById("jobs-list"),
  };

  /** @type {Array<Record<string, string>>} */
  let allJobs = [];

  function setStatusView(view) {
    els.loadingState.hidden = view !== "loading";
    els.errorState.hidden = view !== "error";
    els.emptyState.hidden = view !== "empty";
    els.jobsList.hidden = view !== "list";
  }

  function safeExternalUrl(rawUrl) {
    if (typeof rawUrl !== "string" || !rawUrl.trim()) {
      return null;
    }
    try {
      const parsed = new URL(rawUrl.trim());
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.href;
      }
    } catch {
      return null;
    }
    return null;
  }

  function formatPostedDate(isoDate) {
    if (typeof isoDate !== "string" || !isoDate.trim()) {
      return "Date unavailable";
    }
    const trimmed = isoDate.trim();
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(trimmed);
    if (!match) {
      return trimmed;
    }
    const year = Number(match[1]);
    const month = Number(match[2]) - 1;
    const day = Number(match[3]);
    const dt = new Date(Date.UTC(year, month, day));
    if (Number.isNaN(dt.getTime())) {
      return trimmed;
    }
    return new Intl.DateTimeFormat(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      timeZone: "UTC",
    }).format(dt);
  }

  function populateCities(jobs) {
    const cityCounts = new Map();
    for (const job of jobs) {
      const city = (job.city || "").trim();
      if (!city) continue;
      cityCounts.set(city, (cityCounts.get(city) || 0) + 1);
    }

    const sortedCities = Array.from(cityCounts.keys()).sort((a, b) =>
      a.localeCompare(b)
    );

    const previous = els.citySelect.value;
    els.citySelect.replaceChildren();

    const allOption = document.createElement("option");
    allOption.value = "";
    allOption.textContent = `All cities (${jobs.length})`;
    els.citySelect.appendChild(allOption);

    for (const city of sortedCities) {
      const option = document.createElement("option");
      option.value = city;
      option.textContent = `${city} (${cityCounts.get(city)})`;
      els.citySelect.appendChild(option);
    }

    if (previous && cityCounts.has(previous)) {
      els.citySelect.value = previous;
    } else {
      els.citySelect.value = "";
    }
  }

  function createJobCard(job) {
    const item = document.createElement("li");
    item.className = "job-card";

    const header = document.createElement("div");
    header.className = "job-card-header";

    const title = document.createElement("h2");
    title.className = "job-title";
    title.textContent = job.title || "Untitled role";

    const company = document.createElement("p");
    company.className = "job-company";
    company.textContent = job.company || "Company not listed";

    header.append(title, company);

    const badges = document.createElement("div");
    badges.className = "job-badges";

    if (job.city) {
      const cityBadge = document.createElement("span");
      cityBadge.className = "badge badge-city";
      cityBadge.textContent = job.city;
      badges.appendChild(cityBadge);
    }

    if (job.experience) {
      const expBadge = document.createElement("span");
      expBadge.className = "badge badge-exp";
      expBadge.textContent = job.experience;
      badges.appendChild(expBadge);
    }

    const footer = document.createElement("div");
    footer.className = "job-card-footer";

    const posted = document.createElement("span");
    posted.className = "job-posted";
    const timeEl = document.createElement("time");
    if (job.posted_on) {
      timeEl.dateTime = job.posted_on;
    }
    timeEl.textContent = `Posted ${formatPostedDate(job.posted_on)}`;
    posted.appendChild(timeEl);

    const safeUrl = safeExternalUrl(job.url);
    let linkEl;
    if (safeUrl) {
      linkEl = document.createElement("a");
      linkEl.className = "card-link";
      linkEl.href = safeUrl;
      linkEl.target = "_blank";
      linkEl.rel = "noopener noreferrer";
      linkEl.textContent = "Apply";
      linkEl.setAttribute(
        "aria-label",
        `Apply for ${job.title || "job"} at ${job.company || "company"} (opens in new tab)`
      );
    } else {
      linkEl = document.createElement("span");
      linkEl.className = "card-link card-link--disabled";
      linkEl.textContent = "No link";
    }

    footer.append(posted, linkEl);
    item.append(header, badges, footer);
    return item;
  }

  function renderFilteredJobs() {
    const query = els.searchInput.value.trim().toLowerCase();
    const selectedCity = els.citySelect.value;

    els.clearSearchBtn.hidden = query.length === 0;
    const hasActiveFilter = query.length > 0 || selectedCity !== "";
    els.resetFiltersBtn.hidden = !hasActiveFilter;

    const filtered = allJobs.filter((job) => {
      if (selectedCity && (job.city || "").trim() !== selectedCity) {
        return false;
      }
      if (query) {
        const title = (job.title || "").toLowerCase();
        const company = (job.company || "").toLowerCase();
        return title.includes(query) || company.includes(query);
      }
      return true;
    });

    const total = allJobs.length;
    const count = filtered.length;
    const countNoun = count === 1 ? "job" : "jobs";
    const totalNoun = total === 1 ? "job" : "jobs";
    els.resultsCount.textContent = hasActiveFilter
      ? `Showing ${count} of ${total} fresher ${totalNoun}`
      : `${count} fresher ${countNoun}`;

    if (count === 0) {
      els.jobsList.replaceChildren();
      setStatusView("empty");
      return;
    }

    const fragment = document.createDocumentFragment();
    for (const job of filtered) {
      fragment.appendChild(createJobCard(job));
    }
    els.jobsList.replaceChildren(fragment);
    setStatusView("list");
  }

  function resetFilters() {
    els.searchInput.value = "";
    els.citySelect.value = "";
    renderFilteredJobs();
    els.searchInput.focus();
  }

  function showLoadError(err) {
    const isFileProtocol = window.location.protocol === "file:";
    els.fileProtocolHint.hidden = !isFileProtocol;

    if (isFileProtocol) {
      els.errorMessage.textContent =
        "This page was opened directly via file://, so the browser blocked loading ./jobs.json.";
    } else {
      els.errorMessage.textContent =
        err && err.message
          ? `Could not load fresher jobs (${err.message}).`
          : "Could not load fresher jobs from ./jobs.json.";
    }

    els.resultsCount.textContent = "Unable to load jobs";
    setStatusView("error");
  }

  async function loadJobs() {
    els.resultsCount.textContent = "Loading fresher jobs...";
    setStatusView("loading");

    try {
      const response = await fetch(FEED_URL, { cache: "no-cache" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      if (!Array.isArray(data)) {
        throw new Error("Unexpected feed format (expected an array)");
      }
      allJobs = data;
      populateCities(allJobs);
      renderFilteredJobs();
    } catch (err) {
      showLoadError(err);
    }
  }

  els.searchInput.addEventListener("input", renderFilteredJobs);
  els.citySelect.addEventListener("change", renderFilteredJobs);
  els.clearSearchBtn.addEventListener("click", () => {
    els.searchInput.value = "";
    renderFilteredJobs();
    els.searchInput.focus();
  });
  els.resetFiltersBtn.addEventListener("click", resetFilters);
  els.emptyResetBtn.addEventListener("click", resetFilters);
  els.retryBtn.addEventListener("click", loadJobs);

  loadJobs();
})();
