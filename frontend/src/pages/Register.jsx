import { useLanguage, useSpeakAlert } from "../lib/i18n";import { Link, useNavigate } from "react-router-dom";
import { api, setSession } from "../lib/api";
import React, { useState } from "react";
import "./Register.css";

function Register() {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [message, setMessage] = useState("");
  useSpeakAlert(message);

  const [formData, setFormData] = useState({
    name: "",
    email: "",
    phone: "",
    password: "",
    confirmPassword: "",
    terms: false
  });

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;

    setFormData({
      ...formData,
      [name]: type === "checkbox" ? checked : value
    });

    setMessage("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (formData.password.length < 8) {setMessage('Password must be at least 8 characters.');return;}
    if (formData.password !== formData.confirmPassword) {setMessage('Passwords do not match.');return;}
    if (!formData.terms) {setMessage('Please accept the Terms.');return;}
    setMessage('');setLoading(true);
    try {
      const session = await api('/api/auth/register', { method: 'POST', body: { name: formData.name, email: formData.email, password: formData.password } });
      setSession(session);navigate('/dashboard');
    } catch (err) {setMessage(err.message);} finally
    {setLoading(false);}
  };

  return (
    <div className="register-page">

      <nav className="register-navbar">
        <a href="/" className="register-logo">{t("ReVive AI ♻")}

        </a>

        <a href="/" className="register-home">{t("Back to Home")}

        </a>
      </nav>

      <main className="register-container">

        <div className="register-card">

          <div className="register-heading">
            <span className="register-icon">♻</span>

            <h1>{t("Create Your Account")}</h1>

            <p>{t("Join ReVive AI and give unwanted items a meaningful second life.")}


            </p>
          </div>

          <form onSubmit={handleSubmit}>

            <div className="register-field">
              <label htmlFor="reg-name">{t("Full Name")}</label>
              <input
                type="text"
                id="reg-name" name="name"
                placeholder={t("Enter your full name")}
                value={formData.name}
                onChange={handleChange}
                required />
              
            </div>

            <div className="register-field">
              <label htmlFor="reg-email">{t("Email Address")}</label>
              <input
                type="email"
                id="reg-email" name="email"
                placeholder={t("Enter your email address")}
                value={formData.email}
                onChange={handleChange}
                required />
              
            </div>

            <div className="register-field">
              <label htmlFor="reg-phone">{t("Phone Number (optional; stays on this form only)")}</label>
              <input
                type="tel"
                id="reg-phone" name="phone"
                placeholder={t("Enter your 10-digit phone number")}
                value={formData.phone}
                onChange={handleChange}
                pattern="[0-9]{10}"
                maxLength="10" />
              
            </div>

            <div className="register-field">
              <label htmlFor="reg-password">{t("Password")}</label>

              <div className="register-password">
                <input
                  type={showPassword ? "text" : "password"}
                  id="reg-password" name="password"
                  placeholder={t("Create a password")}
                  value={formData.password}
                  onChange={handleChange}
                  minLength="8"
                  required />
                

                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}>
                  
                  {t(showPassword ? "Hide" : "Show")}
                </button>
              </div>
            </div>

            <div className="register-field">
              <label htmlFor="reg-confirmPassword">{t("Confirm Password")}</label>

              <div className="register-password">
                <input
                  type={showConfirmPassword ? "text" : "password"}
                  id="reg-confirmPassword" name="confirmPassword"
                  placeholder={t("Confirm your password")}
                  value={formData.confirmPassword}
                  onChange={handleChange}
                  required />
                

                <button
                  type="button"
                  className="password-toggle"
                  onClick={() =>
                  setShowConfirmPassword(!showConfirmPassword)
                  }>
                  
                  {t(showConfirmPassword ? "Hide" : "Show")}
                </button>
              </div>
            </div>

            <div className="register-terms">
              <input
                type="checkbox"
                id="reg-terms" name="terms"
                checked={formData.terms}
                onChange={handleChange} />
              

              <label htmlFor="reg-terms">{t("I agree to the Terms and Conditions and Privacy Policy.")}


              </label>
            </div>

            {t(message &&
            <p className="register-message" role="alert">
                {errorText(message)}
              </p>)
            }

            <button type="submit" className="register-submit">{t("Create Account")}

            </button>

          </form>

          <div className="register-login">{t("Already have an account?")}

            <Link to="/login">{t("Login")}</Link>
          </div>

        </div>

      </main>

    </div>);

}

export default Register;
