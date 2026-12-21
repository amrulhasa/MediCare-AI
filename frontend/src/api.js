
const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

let refreshPromise = null;
let onAccessTokenRefreshed = null;

export function setAuthTokenUpdater(callback) {
  onAccessTokenRefreshed = callback;
}

function getErrorMessage(data) {
  if (typeof data?.detail === "string") {
    return data.detail;
  }

  if (typeof data?.message === "string") {
    return data.message;
  }

  const messages = [];

  function collectMessages(value, field = "") {
    if (typeof value === "string") {
      messages.push(field ? `${field}: ${value}` : value);
      return;
    }

    if (Array.isArray(value)) {
      value.forEach((item) => collectMessages(item, field));
      return;
    }

    if (value && typeof value === "object") {
      Object.entries(value).forEach(([key, item]) => {
        collectMessages(item, key);
      });
    }
  }

  collectMessages(data);

  return messages.length
    ? messages.join(" ")
    : "Something went wrong. Please try again.";
}

async function parseResponse(response) {
  return response.json().catch(() => ({}));
}

function createApiError(response, data) {
  const error = new Error(getErrorMessage(data));

  error.status = response.status;
  error.data = data;

  return error;
}


async function fetchRequest(endpoint, options, token) {
  const {
    method = "GET",
    body,
    headers = {},
  } = options;

  const requestHeaders = {
    ...headers,
  };

  const isFormData = body instanceof FormData;

  if (body !== undefined && !isFormData) {
    requestHeaders["Content-Type"] = "application/json";
  }

  if (token) {
    requestHeaders.Authorization = `Bearer ${token}`;
  }

  return fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers: requestHeaders,
    body:
      body === undefined
        ? undefined
        : isFormData
          ? body
          : JSON.stringify(body),
  });
}

async function refreshAccessToken() {
  if (refreshPromise) {
    return refreshPromise;
  }

  refreshPromise = (async () => {
    const refresh = sessionStorage.getItem("refreshToken");

    if (!refresh) {
      throw new Error("Refresh token is missing. Please log in again.");
    }

    let response;

    try {
      response = await fetch(`${API_BASE_URL}/api/accounts/refresh/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ refresh }),
      });
    } catch {
      throw new Error(
        "Cannot connect to the server while refreshing your session."
      );
    }

    const data = await parseResponse(response);

    if (!response.ok || !data.access) {
      sessionStorage.removeItem("refreshToken");

      if (onAccessTokenRefreshed) {
        onAccessTokenRefreshed(null);
      }

      throw createApiError(response, data);
    }

    // Save a rotated refresh token if the backend returns one.
    if (data.refresh) {
      sessionStorage.setItem("refreshToken", data.refresh);
    }

    // Update the Access Token in AuthContext.
    if (onAccessTokenRefreshed) {
  onAccessTokenRefreshed(data.access, data.refresh ?? null);
}

    return data.access;
  })();

  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

async function apiRequest(endpoint, options = {}) {
  const { token } = options;

  let response;

  try {
    response = await fetchRequest(endpoint, options, token);
  } catch (error) {
    if (error.status) {
      throw error;
    }

    throw new Error(
      "Cannot connect to the server. Please check whether the backend is running."
    );
  }

  // Only attempt refresh when an authenticated request returns 401.
  if (response.status === 401 && token) {
    let newAccessToken;

    try {
      newAccessToken = await refreshAccessToken();
    } catch (error) {
      throw error;
    }

    // Retry the original request once with the new Access Token.
    try {
      response = await fetchRequest(
        endpoint,
        options,
        newAccessToken
      );
    } catch {
      throw new Error(
        "Cannot connect to the server. Please check whether the backend is running."
      );
    }
  }

  const data = await parseResponse(response);

  if (!response.ok) {
    throw createApiError(response, data);
  }

  return data;
}

export const authAPI = {
  login(credentials) {
    return apiRequest("/api/accounts/login/", {
      method: "POST",
      body: credentials,
    });
  },

  registerOwner(details) {
    return apiRequest("/api/accounts/register/", {
      method: "POST",
      body: details,
    });
  },

  verifyEmail(uidb64, token) {
    return apiRequest(
      `/api/accounts/verify-email/${encodeURIComponent(uidb64)}/${encodeURIComponent(token)}/`
    );
  },

  requestPasswordReset(email) {
    return apiRequest("/api/accounts/password-reset/", {
      method: "POST",
      body: { email },
    });
  },

  confirmPasswordReset(details) {
    return apiRequest("/api/accounts/password-reset/confirm/", {
      method: "POST",
      body: details,
    });
  },

  refreshToken(refresh) {
    return apiRequest("/api/accounts/refresh/", {
      method: "POST",
      body: { refresh },
    });
  },

  logout(refresh, accessToken) {
    return apiRequest("/api/accounts/logout/", {
      method: "POST",
      body: { refresh },
      token: accessToken,
    });
  },
};

export { apiRequest, API_BASE_URL };
