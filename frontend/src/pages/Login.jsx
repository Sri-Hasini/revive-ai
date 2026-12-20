import { useLanguage, useSpeakAlert } from "../lib/i18n";import { Link, useNavigate } from "react-router-dom";
import { api, setSession } from "../lib/api";
import React, { useState } from "react";
import "./Login.css";

function Login() {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  useSpeakAlert(message);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) {setMessage('Please complete both fields.');return;}
    setMessage('');setLoading(true);
    try {
      const session = await api('/api/auth/login', { method: 'POST', body: { email, password } });
      setSession(session);
      navigate('/dashboard');
    } catch (err) {setMessage(err.message);} finally
    {setLoading(false);}
  };

  return (
    <div className="login-page">

      <nav className="login-navbar">
        <a href="/" className="login-logo">{t("ReVive AI") + " "}
          <span>♻</span>
        </a>

        <a href="/" className="back-home">{t("← Back to Home")}

        </a>
      </nav>

      <main className="login-container">

        <div className="login-left">
          <div className="login-tag">{t("♻ SUSTAINABLE LIVING, SMARTER FUTURE")}

          </div>

          <h1>{t("Welcome Back to")}

            <span>{" " + t("ReVive AI!")}</span>
          </h1>

          <p>{t("Every item deserves a second chance. Sign in and continue your journey towards a greener and more sustainable future.")}



          </p>

          <div className="login-illustration">
            <div className="login-plant">🌱</div>
            <h2>{t("Reuse. Recycle. Revive.")}</h2>
            <p>{t("Small actions create a better tomorrow.")}</p>
          </div>
        </div>

        <div className="login-right">

          <div className="login-card">

            <div className="login-card-icon">♻</div>

            <h2>{t("Sign In")}</h2>

            <p className="login-subtitle">{t("Enter your details to access your account.")}

            </p>

            <form onSubmit={handleSubmit}>

              <div className="login-input-group">
                <label htmlFor="email">{t("Email Address")}</label>

                <input
                  id="email"
                  type="email"
                  placeholder={t("Enter your email address")}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required />
                
              </div>

              <div className="login-input-group">
                <label htmlFor="password">{t("Password")}</label>

                <div className="password-wrapper">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    placeholder={t("Enter your password")}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required />
                  

                  <button
                    type="button"
                    className="toggle-password"
                    onClick={() => setShowPassword(!showPassword)}>
                    
                    {t(showPassword ? "Hide" : "Show")}
                  </button>
                </div>
              </div>

              <div className="login-options">
                <label className="remember-me">
                  <input type="checkbox" />{t("Remember me")}

                </label>

                <button
                  type="button"
                  className="forgot-password"
                  onClick={() =>
                  setMessage("Password recovery will be available soon.")
                  }>{t("Forgot Password?")}


                </button>
              </div>

              <button type="submit" className="login-submit">
                {t(loading ? "Signing in…" : "Login to Your Account →")}
              </button>

              {t(message &&
              <p className="login-message" role="status">
                  {errorText(message)}
                </p>)
              }

            </form>

            <div className="login-divider">
              <span>{t("OR")}</span>
            </div>

            
<p className="signup-text">{t("Don't have an account?")}
              {" "}
  <a href="/register">{t("Create Account")}</a>
</p>

<p className="signup-text" style={{ marginTop: "18px" }}>{t("Want to explore the platform first?")}
              {" "}
  <a href="/dashboard">{t("Try Dashboard Demo →")}

              </a>
</p>


            <div className="login-footer"><strong>{t("Sandbox demo accounts:")}</strong><br />{t("user@example.com · partner@example.com · admin@example.com")}<br />{t("Password (local demo): DemoPass123!")}<br /><br />{t("By continuing, you agree to use ReVive AI responsibly and contribute towards a sustainable future.")}


            </div>

          </div>

        </div>

      </main>

      <footer className="login-bottom">{t("© 2026 ReVive AI. Reuse more. Waste less. Revive the future.")}

      </footer>

    </div>);

}

export default Login;
