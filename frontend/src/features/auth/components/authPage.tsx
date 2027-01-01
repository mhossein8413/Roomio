
"use client";

import LoginForm from "./loginForm";
import DormitoryIllustration from "./svg";
import "../styles/auth.css";
import { Building2 } from "lucide-react";


export default function AuthPage() {

  return (
    <main className="auth-page" dir="rtl">
      <div className="auth-page-accent auth-page-accent-one" />
      <div className="auth-page-accent auth-page-accent-two" />

      <section className="auth-card">
        <aside className="auth-visual-panel">
          <div className="auth-brand auth-brand-light">
            <span className="auth-brand-mark">
              <Building2/>
            </span>

            <span>
              <strong>خوابگاه هوشمند</strong>
              <small>سامانه مدیریت امور دانشجویی</small>
            </span>
          </div>

          <div className="auth-visual-copy">
            <span className="auth-eyebrow">
              خانه دوم شما در دانشگاه
            </span>

            <h2>آرامش بیشتر، مدیریت ساده‌تر</h2>

            <p>
              همه خدمات خوابگاه، از انتخاب اتاق و تخت تا پیگیری
              درخواست‌ها، در یک فضای یکپارچه.
            </p>
          </div>

          <DormitoryIllustration />

          <div className="auth-security-note">
            <span className="auth-security-dot" />
            محیطی یکپارچه برای مدیریت امور خوابگاه
          </div>
        </aside>

        <div className="auth-form-panel">
          <div className="auth-mobile-brand">
            <span className="auth-brand-mark">
              <span aria-hidden="true">♟</span>
            </span>

            <span>
              <strong>خوابگاه هوشمند</strong>
              <small>سامانه مدیریت امور دانشجویی</small>
            </span>
          </div>

          <header className="auth-form-header">
            <span className="auth-eyebrow">
              سامانه یکپارچه خوابگاه
            </span>

            <h1>
              خوش آمدید
            </h1>

            <p>
              برای دسترسی به پنل دانشجویی وارد حساب خود شوید.
            </p>
          </header>

            <LoginForm
            />
        </div>
      </section>

      <footer className="auth-footer">
        دانشگاه · معاونت دانشجویی · تمامی حقوق محفوظ است
      </footer>
    </main>
  );
}
