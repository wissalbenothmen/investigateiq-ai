import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'
import type { User } from '../types'

interface AuthState {
  token: string | null
  user: Pick<User, 'email' | 'full_name' | 'role'> | null
  setAuth: (token: string, user: AuthState['user']) => void
  logout: () => void
}

/**
 * NOTE: this app currently stores JWT in `localStorage` for portability against
 * the local FastAPI dev server. For production, swap the backend to set an
 * `httpOnly; SameSite=Strict; Secure` refresh cookie and short-lived access
 * tokens — see SECURITY.md.
 */
export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
    }),
    {
      name: 'investigateiq-auth',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({ token: state.token, user: state.user }),
    },
  ),
)
