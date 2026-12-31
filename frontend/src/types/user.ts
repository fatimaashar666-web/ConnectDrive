
// Data sent when registering a new user
export interface UserRegister {
  full_name: string;
  email: string;
  password: string;
}

// User returned after registration
export interface RegisteredUserResponse {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_email_verified: boolean;
}

export interface RegisterResponse {
  message: string;
  user: RegisteredUserResponse;
}

// Data sent when logging in
export interface UserLogin {
  email: string;
  password: string;
}

// User data returned by FastAPI
export interface UserResponse {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
  is_email_verified: boolean;
  email_verified_at: string | null;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

// Cookie-based login response
export interface CookieLoginResponse {
  message: string;
  token_type: string;
  expires_in: number;
  csrf_token: string;
}

// Cookie-based refresh response
export interface CookieRefreshResponse {
  message: string;
  csrf_token: string;
}

// Token-based authentication response.
// Retain only if you still use token-based authentication.
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// Token-based refresh request.
// Retain only if another part of your application uses it.
export interface RefreshTokenRequest {
  refresh_token: string;
}

// Data sent when updating a user's profile
export interface UserUpdate {
  full_name: string;
}
