
import { useState } from "react";
import { Activity, Eye, EyeOff, LockKeyhole, Mail, UserRound } from "lucide-react";
import { login, register, getCurrentUser, type User } from "./api/auth";
import "./Auth.css";

interface AuthPageProps {
  onAuthenticated: (user: User) => void;
}

function AuthPage({ onAuthenticated }: AuthPageProps) {
  const [isRegister, setIsRegister] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      if (isRegister) {
        await register({
          full_name: fullName,
          email,
          password,
        });
      }

      await login({ email, password });

      const user = await getCurrentUser();
      onAuthenticated(user);
    } catch (err: any) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : "Authentication failed. Please check your details."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-layout">
      <div className="auth-brand">
        <div className="auth-brand-icon">
          <Activity size={24} />
        </div>
        <div>
          <h2>InsightFlow</h2>
          <span>AI ANALYTICS PLATFORM</span>
        </div>
      </div>

      <div className="auth-card">
        <div className="auth-heading">
          <div className="auth-icon">
            <Activity size={25} />
          </div>
          <h1>{isRegister ? "Create your account" : "Welcome back"}</h1>
          <p>
            {isRegister
              ? "Start turning your business data into insights."
              : "Sign in to continue to your data workspace."}
          </p>
        </div>

        <form onSubmit={handleSubmit}>
          {isRegister && (
            <label className="auth-field">
              Full name
              <div className="auth-input-wrap">
                <UserRound size={18} />
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your full name"
                  minLength={2}
                  maxLength={150}
                  required
                />
              </div>
            </label>
          )}

          <label className="auth-field">
            Email address
            <div className="auth-input-wrap">
              <Mail size={18} />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
              />
            </div>
          </label>

          <label className="auth-field">
            Password
            <div className="auth-input-wrap">
              <LockKeyhole size={18} />
              <input
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                minLength={isRegister ? 8 : undefined}
                maxLength={128}
                required
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label="Toggle password visibility"
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {isRegister && (
              <span className="auth-hint">At least 8 characters</span>
            )}
          </label>

          {error && <div className="auth-error">{error}</div>}

          <button className="auth-submit" type="submit" disabled={loading}>
            {loading
              ? "Please wait..."
              : isRegister
                ? "Create account"
                : "Sign in"}
          </button>
        </form>

        <div className="auth-switch">
          {isRegister ? "Already have an account?" : "New to InsightFlow?"}
          <button
            type="button"
            onClick={() => {
              setIsRegister(!isRegister);
              setError("");
            }}
          >
            {isRegister ? "Sign in" : "Create account"}
          </button>
        </div>
      </div>

      <p className="auth-footer">
        InsightFlow AI · Automated Data Engineering & Business Intelligence
      </p>
    </div>
  );
}

export default AuthPage;
