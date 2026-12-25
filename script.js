const HIGH_SCORE_KEY = "space_invaders_high_score";
const SUPABASE_URL = "https://crrnvxqifplowqdhayap.supabase.co";
const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_5lU4dsO4tnwUZmlixQ0sHQ_sDoW7SUz";
const TABLE_ENDPOINT = `${SUPABASE_URL}/rest/v1/leaderboard`;

const BLOCKED_TERMS = [
    "slur1", "slur2", "fuck", "shit", "bitch", "asshole", "cunt", "nazi", "fag", "retard"
];

let pendingScore = null;

// Hand off immediately when iframe HTML loads so Pygbag isn't double-covered
const gameFrame = document.getElementById("game-frame");
const gameLoader = document.getElementById("game-loader");

function hideGameLoader() {
    gameLoader.classList.add("is-hidden");
}

gameFrame.addEventListener("load", hideGameLoader, { once: true });
setTimeout(hideGameLoader, 5000);

function normalizeCallsign(raw) {
    return String(raw || "")
        .toLowerCase()
        .replace(/0/g, "o")
        .replace(/[1!|]/g, "i")
        .replace(/3/g, "e")
        .replace(/4/g, "a")
        .replace(/5/g, "s")
        .replace(/7/g, "t")
        .replace(/[^a-z0-9]/g, "")
        .replace(/(.)\1{2,}/g, "$1$1");
}

function isCleanCallsign(name) {
    const cleaned = name.trim();
    if (cleaned.length < 2 || cleaned.length > 16) return false;
    const norm = normalizeCallsign(cleaned);
    return !BLOCKED_TERMS.some((term) => norm.includes(term));
}

function getHighScore() {
    return Number(localStorage.getItem(HIGH_SCORE_KEY)) || 0;
}

function updateHighScore(score) {
    const current = getHighScore();
    if (score > current) {
        localStorage.setItem(HIGH_SCORE_KEY, String(score));
        document.getElementById("high-score-value").textContent = score;
        return true;
    }
    return false;
}

document.getElementById("high-score-value").textContent = getHighScore();

function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
    }[c]));
}

function showLeaderboardSkeleton() {
    const list = document.getElementById("leaderboard-list");
    list.className = "skeleton-list";
    list.setAttribute("aria-busy", "true");
    list.innerHTML = Array.from({ length: 5 }, () => '<li class="skeleton-row"></li>').join("");
}

function renderLeaderboard(scores) {
    const list = document.getElementById("leaderboard-list");
    list.className = "";
    list.removeAttribute("aria-busy");
    const top = (Array.isArray(scores) ? scores : [])
        .filter((x) => typeof x.score === "number" && x.name && isCleanCallsign(x.name))
        .sort((a, b) => b.score - a.score)
        .slice(0, 10);

    list.innerHTML = top.length
        ? top.map((e, i) => {
            const scoreClass = i < 3 ? ' class="top-score"' : '';
            return `<li>${escapeHtml(e.name)} — <strong${scoreClass}>${e.score}</strong></li>`;
        }).join("")
        : "<li>No scores yet</li>";
}

async function loadLeaderboard() {
    const list = document.getElementById("leaderboard-list");
    showLeaderboardSkeleton();
    try {
        const url = `${TABLE_ENDPOINT}?select=name,score&order=score.desc&limit=10`;
        const res = await fetch(url, {
            headers: {
                apikey: SUPABASE_PUBLISHABLE_KEY,
            },
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const scores = await res.json();
        renderLeaderboard(scores);
    } catch (err) {
        list.className = "";
        list.removeAttribute("aria-busy");
        list.innerHTML = `<li>Leaderboard unavailable (${escapeHtml(err.message)})</li>`;
    }
}

window.handleGameOver = function (score) {
    pendingScore = Math.max(0, Math.floor(Number(score) || 0));
    const isNewBest = updateHighScore(pendingScore);
    document.getElementById("final-score-text").textContent =
        isNewBest
            ? `New High Score! — ${pendingScore}`
            : `Run Finished — Score: ${pendingScore}`;
    document.getElementById("status-msg").textContent = "";
    document.getElementById("submit-box").classList.add("active");
};

document.getElementById("refresh-btn").addEventListener("click", loadLeaderboard);

document.getElementById("submit-btn").addEventListener("click", async () => {
    const name = document.getElementById("player-name").value.trim();
    const statusEl = document.getElementById("status-msg");
    if (!isCleanCallsign(name)) {
        statusEl.textContent = "Use a 2–16 character callsign without blocked words.";
        return;
    }
    if (pendingScore === null) {
        statusEl.textContent = "Finish a game run to submit a score.";
        return;
    }

    statusEl.textContent = "Submitting...";
    try {
        const res = await fetch(TABLE_ENDPOINT, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                apikey: SUPABASE_PUBLISHABLE_KEY,
                Prefer: "return=representation",
            },
            body: JSON.stringify([{ name, score: pendingScore }]),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        pendingScore = null;
        document.getElementById("player-name").value = "";
        document.getElementById("submit-box").classList.remove("active");
        statusEl.textContent = "Published to global leaderboard!";
        await loadLeaderboard();
    } catch (err) {
        statusEl.textContent = `Submit failed: ${err.message}`;
    }
});

loadLeaderboard();