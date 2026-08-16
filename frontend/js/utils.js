// ─── Department Dictionary ───────────────────────────────────────────────────
const DEPARTMENTS = {
    "AIDS": "Artificial Intelligence & Data Science",
    "CSE": "Computer Science & Engineering",
    "ECE": "Electronics & Communication Engineering",
    "EEE": "Electrical & Electronics Engineering",
    "MECH": "Mechanical Engineering",
    "IT": "Information Technology",
    "CIVIL": "Civil Engineering",
    "BIOTECH": "Biotechnology Engineering",
    "BME": "Biomedical Engineering",
    "AUTO": "Automobile Engineering"
};

function getDepartmentFullName(code) {
    if (!code) return "Student";
    const upper = code.trim().toUpperCase();
    if (DEPARTMENTS[upper]) {
        return `${DEPARTMENTS[upper]} (${upper})`;
    }
    // Check if it's already a full name
    for (const [k, v] of Object.entries(DEPARTMENTS)) {
        if (code.toLowerCase() === v.toLowerCase()) {
            return `${v} (${k})`;
        }
    }
    return code;
}

function getDepartmentShort(code) {
    if (!code) return "";
    const upper = code.trim().toUpperCase();
    if (DEPARTMENTS[upper]) return upper;
    for (const [k, v] of Object.entries(DEPARTMENTS)) {
        if (code.toLowerCase().includes(v.toLowerCase()) || code.toLowerCase().includes(k.toLowerCase())) {
            return k;
        }
    }
    return code;
}

// ─── Availability Slot Helpers ───────────────────────────────────────────────
function formatSlot(slot) {
    if (!slot) return "";
    if (typeof slot === "string") return slot;
    const day = slot.day && slot.day !== "Any" ? slot.day : "Flexible Days";
    const start = slot.start_time || "";
    const end = slot.end_time && slot.end_time !== "Unknown" ? slot.end_time : "";
    
    if (start && end) return `${day} • ${start} – ${end}`;
    if (start) return `${day} • ${start}`;
    return day;
}

function getAvailabilityLabel(availability) {
    if (!availability || !availability.length) return "⏰ Flexible Schedule";
    if (typeof availability === "string") return availability;
    
    return availability.map(slot => {
        if (!slot) return "";
        if (typeof slot === "string") return slot;
        const day = slot.day && slot.day !== "Any" ? slot.day : "Flexible";
        const start = slot.start_time || "";
        const end = slot.end_time && slot.end_time !== "Unknown" ? slot.end_time : "";
        if (start && end) return `${day} (${start}–${end})`;
        if (start) return `${day} (${start})`;
        return `${day}`;
    }).filter(Boolean).join(", ");
}

// ─── Shared helper: load current user into sidebar ───────────────────────────
async function loadSidebarUser() {
    const token = localStorage.getItem("access_token");
    if (!token) return;
    try {
        const user = await apiFetch("/auth/me", { headers: getAuthHeaders() });
        const nameEl = document.getElementById("sidebar-name");
        const metaEl = document.getElementById("sidebar-meta");
        const sidebarAvatar = document.getElementById("sidebar-avatar");
        const headerAvatar = document.getElementById("header-avatar");
        
        const init = getInitials(user.name);
        if (sidebarAvatar) sidebarAvatar.textContent = init;
        if (headerAvatar) headerAvatar.textContent = init;
        if (nameEl) nameEl.textContent = user.name || "User";
        if (metaEl) {
            const deptCode = getDepartmentShort(user.department);
            metaEl.textContent = `${deptCode}${user.year ? " • " + user.year + getYearSuffix(user.year) + " Year" : ""}`;
        }
        window._currentUser = user;
        return user;
    } catch (e) {
        if (e.message && e.message.includes("401")) {
            localStorage.removeItem("access_token");
        }
    }
}

function getYearSuffix(y) {
    const n = parseInt(y);
    return n === 1 ? "st" : n === 2 ? "nd" : n === 3 ? "rd" : "th";
}

function getTimeGreeting() {
    const h = new Date().getHours();
    if (h < 12) return "Good morning";
    if (h < 17) return "Good afternoon";
    return "Good evening";
}

function getInitials(name) {
    if (!name) return "U";
    const parts = name.trim().split(/\s+/);
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function logout() {
    localStorage.removeItem("access_token");
    window.location.href = "login.html";
}

// Auto-redirect unauthenticated users on protected pages
function requireAuth() {
    if (!localStorage.getItem("access_token")) {
        window.location.href = "login.html";
    }
}

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

