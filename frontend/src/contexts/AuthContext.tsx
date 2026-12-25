import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiService } from "../services/apiService";
import type { UserProfile } from "../types/api";

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  isAuthenticated: boolean;
  signup: (payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    terms_accepted: boolean;
  }) => Promise<UserProfile>;
  signin: (payload: {
    email: string;
    password: string;
    remember_me: boolean;
  }) => Promise<UserProfile>;
  signout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshSession = useCallback(async () => {
    try {
      const profile = await apiService.getMe();
      setUser(profile);
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshSession();
  }, [refreshSession]);

  const signup = async (payload: {
    full_name: string;
    email: string;
    password: string;
    confirm_password: string;
    terms_accepted: boolean;
  }) => {
    const res = await apiService.signup(payload);
    setUser(res.user);
    return res.user;
  };

  const signin = async (payload: {
    email: string;
    password: string;
    remember_me: boolean;
  }) => {
    const res = await apiService.signin(payload);
    setUser(res.user);
    return res.user;
  };

  const signout = async () => {
    try {
      await apiService.signout();
    } finally {
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        signup,
        signin,
        signout,
        refreshSession,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
