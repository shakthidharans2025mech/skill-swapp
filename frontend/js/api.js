const API_BASE_URL = (window.location.origin && window.location.origin.includes(":8000"))
    ? "/api"
    : "http://localhost:8000/api";


function getAuthHeaders(includeContentType = true) {
    const token = localStorage.getItem("access_token");
    const headers = {
        "Authorization": token ? `Bearer ${token}` : ""
    };
    if (includeContentType) {
        headers["Content-Type"] = "application/json";
    }
    return headers;
}

async function apiFetch(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        if (!response.ok) {
            let errorMsg = "API request failed";
            try {
                const errorData = await response.json();
                errorMsg = errorData.detail || errorMsg;
            } catch (e) {}
            throw new Error(errorMsg);
        }
        return await response.json();
    } catch (error) {
        console.error("API Error:", error);
        throw error;
    }
}
