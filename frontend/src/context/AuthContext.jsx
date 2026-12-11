
import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  authAPI,
  setAuthTokenUpdater,
} from "../api";

const AuthContext = createContext(null);

export default AuthContext;

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [accessToken, setAccessToken] = useState(null);

  const [refreshToken, setRefreshToken] = useState(
    () => sessionStorage.getItem("refreshToken")
  );

  // Temporary registration information.
  const [onboardingData, setOnboardingData] = useState(null);

  // Keep AuthContext synchronized with automatic token refresh.
  const handleTokenUpdate = useCallback((newAccessToken, newRefreshToken) => {
    if (!newAccessToken) {
      setAccessToken(null);
      setRefreshToken(null);
      setUser(null);

      sessionStorage.removeItem("refreshToken");
      return;
    }

    setAccessToken(newAccessToken);

    if (newRefreshToken) {
      setRefreshToken(newRefreshToken);
      sessionStorage.setItem("refreshToken", newRefreshToken);
    }
  }, []);

  useEffect(() => {
    setAuthTokenUpdater(handleTokenUpdate);

    return () => {
      setAuthTokenUpdater(null);
    };
  }, [handleTokenUpdate]);

  const login = useCallback(async (credentials) => {
    const response = await authAPI.login(credentials);

    const newAccessToken = response.access;
    const newRefreshToken = response.refresh;

    if (!newAccessToken || !newRefreshToken) {
      throw new Error("Invalid login response from server.");
    }

    setAccessToken(newAccessToken);
    setRefreshToken(newRefreshToken);

    sessionStorage.setItem("refreshToken", newRefreshToken);

    setUser(response.user ?? null);
    setOnboardingData(null);

    return response;
  }, []);

  const registerOwner = useCallback(async (details) => {
    const response = await authAPI.registerOwner(details);

    if (!response.owner || !response.pharmacy) {
      throw new Error("Invalid registration response from server.");
    }

    // Registration does not create an authenticated session.
    setOnboardingData(response);

    return response;
  }, []);

  const clearOnboarding = useCallback(() => {
    setOnboardingData(null);
  }, []);

 const logout = useCallback(async () => {
  const currentRefreshToken = sessionStorage.getItem("refreshToken");

  try {
    if (currentRefreshToken && accessToken) {
      await authAPI.logout(currentRefreshToken, accessToken);
    }
  } finally {
    setUser(null);
    setAccessToken(null);
    setRefreshToken(null);
    setOnboardingData(null);
    sessionStorage.removeItem("refreshToken");
  }
}, [accessToken]);

  const value = useMemo(
    () => ({
      user,
      accessToken,
      refreshToken,
      onboardingData,

      isAuthenticated: Boolean(accessToken),
      isOnboarding: Boolean(onboardingData),

      login,
      registerOwner,
      clearOnboarding,
      logout,
    }),
    [
      user,
      accessToken,
      refreshToken,
      onboardingData,
      login,
      registerOwner,
      clearOnboarding,
      logout,
    ]
  );

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}
