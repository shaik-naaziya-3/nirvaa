import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { clearAuthTokens, getAccessToken, setAuthTokens } from "../api/client";
import { nirvaaApi } from "../api/nirvaaApi";
import type { TokenResponse, User } from "../types/nirvaa";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (body: {
    email: string;
    full_name: string;
    password: string;
    phone_number?: string;
    role?: string;
    home_city?: string;
  }) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await nirvaaApi.me();
      setUser(me);
    } catch {
      clearAuthTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const handleTokenResponse = (res: TokenResponse) => {
    setAuthTokens(res.access_token, res.refresh_token);
    setUser(res.user);
  };

  const login = async (email: string, password: string) => {
    const res = await nirvaaApi.login({ email, password });
    handleTokenResponse(res);
  };

  const register = async (body: {
    email: string;
    full_name: string;
    password: string;
    phone_number?: string;
    role?: string;
    home_city?: string;
  }) => {
    const res = await nirvaaApi.register(body);
    handleTokenResponse(res);
  };

  const logout = () => {
    clearAuthTokens();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
