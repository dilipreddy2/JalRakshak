
// ==========================================
// JalRakshak - Main JavaScript File
// ==========================================

const API = "/api";

// Get stored authentication token
const token = () => localStorage.getItem("jr_access_token");

// Generate request headers
const headers = (extra = {}) => ({
    "Content-Type": "application/json",
    ...(token() ? { Authorization: `Bearer ${token()}` } : {}),
    ...extra
});

// ==========================================
// API REQUEST FUNCTION
// ==========================================

async function api(path, options = {}) {
    const res = await fetch(API + path, {
        ...options,
        headers: headers(options.headers || {})
    });

    const data = await res.json().catch(() => ({}));

    if (!res.ok) {
        throw new Error(data.error || data.msg || "Request failed");
    }

    return data;
}

// ==========================================
// MESSAGE DISPLAY FUNCTION
// ==========================================

function showMessage(id, text, bad = false) {
    const el = document.getElementById(id);

    if (!el) return;

    el.textContent = text;
    el.style.background = bad ? "#fde8e7" : "#e8f5ef";
}

// ==========================================
// AUTHENTICATION FUNCTIONS
// ==========================================

// Logout user
function logout() {
    localStorage.removeItem("jr_access_token");
    location.href = "/login.html";
}

// Check whether user is logged in
function requireLogin() {
    if (!token()) {
        location.href = "/login.html";
    }
}

// ==========================================
// LOGIN FORM
// ==========================================

async function loginForm() {
    const f = document.getElementById("login-form");

    if (!f) return;

    f.addEventListener("submit", async (e) => {
        e.preventDefault();

        try {
            const d = Object.fromEntries(new FormData(f));

            const out = await api("/login", {
                method: "POST",
                body: JSON.stringify(d)
            });

            if (out.access_token) {
                localStorage.setItem("jr_access_token", out.access_token);
            }

            location.href = "/dashboard.html";

        } catch (err) {
            showMessage("message", err.message, true);
        }
    });
}

// ==========================================
// REGISTER FORM
// ==========================================

async function registerForm() {
    const f = document.getElementById("register-form");

    if (!f) return;

    f.addEventListener("submit", async (e) => {
        e.preventDefault();

        try {
            const d = Object.fromEntries(new FormData(f));

            if (d.password !== d.confirm_password) {
                throw Error("Passwords do not match.");
            }

            delete d.confirm_password;

            await api("/register", {
                method: "POST",
                body: JSON.stringify(d)
            });

            showMessage(
                "message",
                "Registration submitted. If email confirmation is enabled, check your inbox, then sign in."
            );

        } catch (err) {
            showMessage("message", err.message, true);
        }
    });
}

// ==========================================
// REPORT WATER LEAKAGE FORM
// ==========================================

async function reportForm() {
    const f = document.getElementById("report-form");

    if (!f) return;

    requireLogin();

    f.addEventListener("submit", async (e) => {
        e.preventDefault();

        try {
            const d = Object.fromEntries(new FormData(f));

            // Photo upload is not implemented yet
            delete d.photo;

            // Convert coordinates into numbers
            d.latitude = d.latitude ? Number(d.latitude) : null;
            d.longitude = d.longitude ? Number(d.longitude) : null;

            await api("/reports", {
                method: "POST",
                body: JSON.stringify(d)
            });

            showMessage("message", "Your report has been submitted.");

            f.reset();

        } catch (err) {
            showMessage("message", err.message, true);
        }
    });

    // Get user's current location
    const geo = document.getElementById("get-location");

    if (geo) {
        geo.onclick = () => navigator.geolocation?.getCurrentPosition(
            (p) => {
                document.getElementById("latitude").value =
                    p.coords.latitude;

                document.getElementById("longitude").value =
                    p.coords.longitude;
            },
            () => {
                showMessage(
                    "message",
                    "Location unavailable. You can enter coordinates later.",
                    true
                );
            }
        );
    }
}

// ==========================================
// TABLE CELL CREATION
// ==========================================

function cell(v) {
    const td = document.createElement("td");

    td.textContent = v ?? "—";

    return td;
}

// ==========================================
// USER DASHBOARD
// ==========================================

async function dashboard() {
    const table = document.getElementById("reports-body");

    if (!table) return;

    requireLogin();

    try {
        const rows = await api("/reports/mine");

        table.innerHTML = "";

        rows.forEach((r) => {
            const tr = document.createElement("tr");

            [
                r.title,
                r.category,
                r.status,
                r.created_at?.slice(0, 10)
            ].forEach((v) => {
                tr.appendChild(cell(v));
            });

            table.appendChild(tr);
        });

        if (!rows.length) {
            table.innerHTML = `
                <tr>
                    <td colspan="4">
                        No reports submitted yet.
                    </td>
                </tr>
            `;
        }

    } catch (e) {
        showMessage("message", e.message, true);
    }
}

// ==========================================
// ADMIN DASHBOARD
// ==========================================

async function adminPage() {
    const body = document.getElementById("admin-body");

    if (!body) return;

    requireLogin();

    try {
        const rows = await api("/admin/reports");

        body.innerHTML = "";

        rows.forEach((r) => {
            const tr = document.createElement("tr");

            // Display report information
            [
                r.title,
                r.category,
                r.status,
                r.user_id
            ].forEach((v) => {
                tr.appendChild(cell(v));
            });

            // Create status dropdown
            const td = document.createElement("td");
            const sel = document.createElement("select");

            [
                "pending",
                "verified",
                "in_progress",
                "resolved",
                "rejected"
            ].forEach((s) => {
                const o = document.createElement("option");

                o.value = s;
                o.textContent = s.replace("_", " ");
                o.selected = s === r.status;

                sel.appendChild(o);
            });

            // Update report status
            sel.onchange = async () => {
                try {
                    await api(`/admin/reports/${r.id}`, {
                        method: "PATCH",
                        body: JSON.stringify({
                            status: sel.value
                        })
                    });

                    showMessage("message", "Status updated.");

                } catch (e) {
                    showMessage("message", e.message, true);
                }
            };

            td.appendChild(sel);
            tr.appendChild(td);
            body.appendChild(tr);
        });

        if (!rows.length) {
            body.innerHTML = `
                <tr>
                    <td colspan="5">
                        No reports found.
                    </td>
                </tr>
            `;
        }

    } catch (e) {
        showMessage("message", e.message, true);
    }
}

// ==========================================
// INITIALIZE APPLICATION
// ==========================================

document.addEventListener("DOMContentLoaded", () => {
    loginForm();
    registerForm();
    reportForm();
    dashboard();
    adminPage();
});
