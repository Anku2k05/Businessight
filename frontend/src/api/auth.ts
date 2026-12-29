
import api from "./client";

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  full_name: string;
  email: string;
  password: string;
}

export interface User {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
}

interface TokenResponse {
  access_token: string;
  token_type: string;
}

export const login = async (data: LoginRequest) => {
  const response = await api.post<TokenResponse>(
    "/api/v1/auth/login",
    data
  );

  localStorage.setItem("access_token", response.data.access_token);

  return response.data;
};

export const register = async (data: RegisterRequest) => {
  const response = await api.post<User>(
    "/api/v1/auth/register",
    data
  );

  return response.data;
};

export const getCurrentUser = async (): Promise<User> => {
  const response = await api.get<User>("/api/v1/auth/me");
  return response.data;
};

export const logout = () => {
  localStorage.removeItem("access_token");
};
