document.addEventListener("DOMContentLoaded", () => {
    // 1. GESTION DE L'ÉCRAN DE CHARGEMENT (3s) + CAPTCHA RÉEL
    const isVerified = document.body.dataset.verified === "true";
    const gatekeeper = document.getElementById("gatekeeper-overlay");

    if (!isVerified && gatekeeper) {
        const loaderPhase = document.getElementById("loader-phase");
        const captchaPhase = document.getElementById("captcha-phase");
        const robotCheckbox = document.getElementById("robot-checkbox");
        const mathBox = document.getElementById("captcha-math-box");
        const questionSpan = document.getElementById("captcha-question");
        const captchaInput = document.getElementById("captcha-input");
        const captchaSubmit = document.getElementById("captcha-submit");
        const captchaError = document.getElementById("captcha-error");

        setTimeout(() => {
            loaderPhase.classList.add("hidden");
            captchaPhase.classList.remove("hidden");
        }, 3000);

        robotCheckbox.addEventListener("change", async () => {
            if (robotCheckbox.checked) {
                const res = await fetch("/api/captcha/challenge");
                const data = await res.json();
                questionSpan.textContent = data.question;
                mathBox.classList.remove("hidden");
                captchaInput.focus();
            }
        });

        captchaSubmit.addEventListener("click", async () => {
            const res = await fetch("/api/captcha/verify", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ answer: captchaInput.value })
            });
            const data = await res.json();
            if (data.verified) {
                gatekeeper.remove();
            } else {
                captchaError.textContent = data.error || "Échec de vérification.";
            }
        });
    }

    // 2. MOTEUR DE RECHERCHE INSTANTANÉ & FILTRES PAR GENRE
    const searchInput = document.getElementById("live-search-input");
    const genrePills = document.querySelectorAll(".genre-pill");
    const resultsSection = document.getElementById("search-results-section");
    const resultsGrid = document.getElementById("search-results-grid");

    let activeGenre = "";
    let debounceTimer = null;

    async function performSearch() {
        const q = searchInput ? searchInput.value.trim() : "";
        if (!q && !activeGenre) {
            if (resultsSection) resultsSection.classList.add("hidden");
            return;
        }

        const params = new URLSearchParams({ q, genre: activeGenre });
        const res = await fetch(`/api/search?${params.toString()}`);
        const data = await res.json();

        if (!resultsGrid || !resultsSection) return;
        resultsSection.classList.remove("hidden");

        if (data.results.length === 0) {
            resultsGrid.innerHTML = `<p class="muted">Aucun anime trouvé pour cette recherche.</p>`;
            return;
        }

        resultsGrid.innerHTML = data.results.map(anime => `
            <a href="/anime/${anime.id}" class="anime-card">
                <div class="poster-wrap">
                    <img src="${anime.poster_path ? '/media/' + anime.poster_path : ''}" alt="${anime.title}">
                    <span class="card-status ${anime.status === 'Terminé' ? 'done' : 'ongoing'}">${anime.status}</span>
                    <span class="card-ep-count">${anime.ep_count} ép.</span>
                </div>
                <div class="card-body">
                    <h3>${anime.title}</h3>
                    <p class="card-meta">${anime.year} • ${anime.genres}</p>
                </div>
            </a>
        `).join("");
    }

    if (searchInput) {
        searchInput.addEventListener("input", () => {
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(performSearch, 200);
        });
    }

    genrePills.forEach(pill => {
        pill.addEventListener("click", () => {
            genrePills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            activeGenre = pill.dataset.genre;
            performSearch();
        });
    });
});