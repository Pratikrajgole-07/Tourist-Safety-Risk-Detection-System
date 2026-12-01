/* =========================================
   0. LOCAL BACKEND CONNECTION
   ========================================= */

// FastAPI serves these pages itself, so API calls always go to the same
// address the page was opened from. Works on any port.
window.API_BASE = window.location.origin;

window.getJson = async (url, options = {}) => {
    const res = await fetch(url, {
        credentials: "include",
        ...options
    });

    const text = await res.text();
    let data = null;

    try {
        data = text ? JSON.parse(text) : null;
    } catch (error) {
        throw new Error("Server returned HTML instead of JSON: " + text.slice(0, 150));
    }

    if (!res.ok) {
        throw new Error(data?.detail || `Request failed (${res.status})`);
    }

    return data;
};