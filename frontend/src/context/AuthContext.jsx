import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = useCallback(async () => {
    const token = localStorage.getItem('aastu_access_token');
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get('/accounts/profile/');
      setUser(data);
    } catch {
      localStorage.removeItem('aastu_access_token');
      localStorage.removeItem('aastu_refresh_token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const login = async (phone_number, password) => {
    const { data } = await api.post('/accounts/login/', { phone_number, password });
    localStorage.setItem('aastu_access_token', data.access);
    localStorage.setItem('aastu_refresh_token', data.refresh);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    const { data } = await api.post('/accounts/register/', payload);
    localStorage.setItem('aastu_access_token', data.access);
    localStorage.setItem('aastu_refresh_token', data.refresh);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    const refresh = localStorage.getItem('aastu_refresh_token');
    try {
      if (refresh) {
        await api.post('/accounts/logout/', { refresh });
      }
    } catch {
      // Ignore logout network error and clear local tokens
    } finally {
      localStorage.removeItem('aastu_access_token');
      localStorage.removeItem('aastu_refresh_token');
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshProfile: loadProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
