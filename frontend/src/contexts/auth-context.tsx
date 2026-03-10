"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import {
  authApi,
  type AuthResponse,
  type LoginPayload,
  type RegisterPayload,
  type UserResponse,
} from "@/lib/api";

interface AuthContextType {
  user: UserResponse | null;
  token: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (data: LoginPayload) => Promise<void>;
  register: (data: RegisterPayload) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const TOKEN_KEY = "sopbrain_access_token";
const REFRESH_KEY = "sopbrain_refresh_token";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const saveTokens = useCallback((accessToken: string, refreshToken: string) => {
    localStorage.setItem(TOKEN_KEY, accessToken);
    localStorage.setItem(REFRESH_KEY, refreshToken);
    setToken(accessToken);
  }, []);

  const clearAuth = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
    setToken(null);
    setUser(null);
  }, []);

  const handleAuthResponse = useCallback(
    (response: AuthResponse) => {
      saveTokens(response.tokens.access_token, response.tokens.refresh_token);
      setUser(response.user);
    },
    [saveTokens]
  );

  const login = useCallback(
    async (data: LoginPayload) => {
      const response = await authApi.login(data);
      handleAuthResponse(response);
    },
    [handleAuthResponse]
  );

  const register = useCallback(
    async (data: RegisterPayload) => {
      const response = await authApi.register(data);
      handleAuthResponse(response);
    },
    [handleAuthResponse]
  );

  const logout = useCallback(() => {
    clearAuth();
  }, [clearAuth]);

  // Restore session on mount
  useEffect(() => {
    const restoreSession = async () => {
      const storedToken = localStorage.getItem(TOKEN_KEY);
      if (!storedToken) {
        setIsLoading(false);
        return;
      }

      try {
        const userData = await authApi.me(storedToken);
        setToken(storedToken);
        setUser(userData);
      } catch {
        // Token expired - try refresh
        const refreshToken = localStorage.getItem(REFRESH_KEY);
        if (refreshToken) {
          try {
            const newTokens = await authApi.refresh(refreshToken);
            saveTokens(newTokens.access_token, newTokens.refresh_token);
            const userData = await authApi.me(newTokens.access_token);
            setUser(userData);
          } catch {
            clearAuth();
          }
        } else {
          clearAuth();
        }
      } finally {
        setIsLoading(false);
      }
    };

    restoreSession();
  }, [clearAuth, saveTokens]);

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isLoading,
        isAuthenticated: !!user && !!token,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
