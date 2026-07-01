import { create } from "zustand";

interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  avatar_url: string | null;
  theme: string;
  timezone: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  setAuth: (user: User, token: string, refreshToken: string) => void;
  clearAuth: () => void;
  updateUser: (user: Partial<User>) => void;
}

export const useAuthStore = create<AuthState>((set) => {
  // Try loading from localStorage if client-side
  let initialUser = null;
  let initialToken = null;
  let initialRefreshToken = null;

  if (typeof window !== "undefined") {
    try {
      const storedUser = localStorage.getItem("netmind_user");
      initialUser = storedUser ? JSON.parse(storedUser) : null;
      initialToken = localStorage.getItem("netmind_token");
      initialRefreshToken = localStorage.getItem("netmind_refresh_token");
    } catch {
      // Ignore storage errors
    }
  }

  return {
    user: initialUser,
    token: initialToken,
    refreshToken: initialRefreshToken,
    isAuthenticated: !!initialToken,
    setAuth: (user, token, refreshToken) => {
      if (typeof window !== "undefined") {
        localStorage.setItem("netmind_user", JSON.stringify(user));
        localStorage.setItem("netmind_token", token);
        localStorage.setItem("netmind_refresh_token", refreshToken);
      }
      set({ user, token, refreshToken, isAuthenticated: true });
    },
    clearAuth: () => {
      if (typeof window !== "undefined") {
        localStorage.removeItem("netmind_user");
        localStorage.removeItem("netmind_token");
        localStorage.removeItem("netmind_refresh_token");
      }
      set({ user: null, token: null, refreshToken: null, isAuthenticated: false });
    },
    updateUser: (updatedFields) => {
      set((state) => {
        if (!state.user) return state;
        const newUser = { ...state.user, ...updatedFields };
        if (typeof window !== "undefined") {
          localStorage.setItem("netmind_user", JSON.stringify(newUser));
        }
        return { user: newUser };
      });
    },
  };
});
