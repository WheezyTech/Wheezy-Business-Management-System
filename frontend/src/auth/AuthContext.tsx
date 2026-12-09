
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import api from "../lib/api";

export interface WBMSUser {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  full_name?: string;
  is_staff: boolean;
  roles?: string[];
  role_assignments?: WBMSRoleAssignment[];
}

export interface WBMSRoleAssignment {
  id: string;
  role: string;
  role_name: string;
  role_code: string;
  company: string | null;
  company_name: string | null;
  assigned_at: string;
}

interface AuthContextType {
  user: WBMSUser | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<WBMSUser | null>(null);
  const [loading, setLoading] = useState(true);

  const logout = () => {
    localStorage.removeItem("wbms_access_token");
    localStorage.removeItem("wbms_refresh_token");
    setUser(null);
  };

  const login = async (email: string, password: string) => {
    const response = await api.post("/auth/login/", {
      email,
      password,
    });

    const { access, refresh } = response.data;

    if (!access || !refresh) {
      throw new Error("The login response did not contain both tokens.");
    }

    localStorage.setItem("wbms_access_token", access);
    localStorage.setItem("wbms_refresh_token", refresh);

    try {
      const profile = await api.get("/auth/me/");
      setUser(profile.data);
    } catch (error) {
      logout();
      throw error;
    }
  };

  useEffect(() => {
    const loadUser = async () => {
      const token = localStorage.getItem("wbms_access_token");

      if (!token) {
        setLoading(false);
        return;
      }

      try {
        const response = await api.get("/auth/me/");
        setUser(response.data);
      } catch {
        logout();
      } finally {
        setLoading(false);
      }
    };

    loadUser();
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }

  return context;
}
