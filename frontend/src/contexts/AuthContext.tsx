import { createContext, useContext, useEffect, useState, ReactNode } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8080';

export type Role = 'student' | 'professor' | 'admin';

export interface AuthUser {
  id: number;
  email: string;
  full_name?: string | null;
  role: Role;
}

interface AuthContextType {
  user: AuthUser | null;
  token: string | null;
  loading: boolean;
  signUp: (email: string, password: string, fullName: string) => Promise<{ error: Error | null }>;
  signIn: (email: string, password: string) => Promise<{ error: Error | null }>;
  signOut: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const storedToken = localStorage.getItem('auth_token');
    const storedUser = localStorage.getItem('auth_user');
    if (storedToken && storedUser) {
      setToken(storedToken);
      try {
        setUser(JSON.parse(storedUser));
      } catch {
        setUser(null);
      }
    }
    setLoading(false);
  }, []);

  const signUp = async (email: string, password: string, fullName: string) => {
    try {
      const res = await fetch(`${API_BASE}/auth/signup`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, full_name: fullName }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        // Handle FastAPI validation errors (422)
        let errorMessage = 'Signup failed';
        if (data.detail) {
          if (Array.isArray(data.detail)) {
            // Validation errors array
            errorMessage = data.detail.map((err: any) => 
              `${err.loc?.join('.') || 'Field'}: ${err.msg || 'Invalid'}`
            ).join(', ');
          } else {
            // Simple error string
            errorMessage = data.detail;
          }
        }
        return { error: new Error(errorMessage) };
      }
      const data = await res.json();
      const newUser: AuthUser = data.user;
      const newToken: string = data.access_token;
      setUser(newUser);
      setToken(newToken);
      localStorage.setItem('auth_token', newToken);
      localStorage.setItem('auth_user', JSON.stringify(newUser));
      return { error: null };
    } catch (err: any) {
      return { error: new Error(err?.message || 'Signup failed. Please try again.') };
    }
  };

  const signIn = async (email: string, password: string) => {
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        // Handle FastAPI validation errors (422)
        let errorMessage = 'Login failed';
        if (data.detail) {
          if (Array.isArray(data.detail)) {
            // Validation errors array
            errorMessage = data.detail.map((err: any) => 
              `${err.loc?.join('.') || 'Field'}: ${err.msg || 'Invalid'}`
            ).join(', ');
          } else {
            // Simple error string
            errorMessage = data.detail;
          }
        }
        return { error: new Error(errorMessage) };
      }
      const data = await res.json();
      const newUser: AuthUser = data.user;
      const newToken: string = data.access_token;
      setUser(newUser);
      setToken(newToken);
      localStorage.setItem('auth_token', newToken);
      localStorage.setItem('auth_user', JSON.stringify(newUser));
      return { error: null };
    } catch (err: any) {
      return { error: new Error(err?.message || 'Login failed. Please try again.') };
    }
  };

  const signOut = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('auth_token');
    localStorage.removeItem('auth_user');
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, signUp, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
