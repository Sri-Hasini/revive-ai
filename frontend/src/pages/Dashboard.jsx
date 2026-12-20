import { useLanguage } from "../lib/i18n";import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, getSession, setSession } from '../lib/api';
import ImpactPanel from '../components/ImpactPanel';
import ReviveWorkbench from '../components/ReviveWorkbench';
import Marketplace from '../components/Marketplace';
import PickupPanel from '../components/PickupPanel';
import './Dashboard.css';
import '../components/Phase2.css';

const BASIC_MENU = [{ name: 'Dashboard', icon: '🏠' }, { name: 'My Impact', icon: '🌱' }, { name: 'Leaderboard', icon: '🏆' }, { name: 'Monthly Reports', icon: '📊' }, { name: 'Smart Revive', icon: '✨' }, { name: 'Browse Items', icon: '🔍' }, { name: 'My Resale Listings', icon: '🏷️' }, { name: 'My Pickups', icon: '🚚' }, { name: 'My Profile', icon: '👤' }];
export default function Dashboard() {const { t, language, speak, voiceEnabled } = useLanguage();
  const navigate = useNavigate();const [session, setLocalSession] = useState(getSession());
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth > 750);
  const [active, setActive] = useState(() => {const p = new URLSearchParams(window.location.search);return ['smart', 'donate'].includes(p.get('section')) ? 'Smart Revive' : p.get('section') === 'browse' ? 'Browse Items' : 'Dashboard';});
  const [items, setItems] = useState([]),[pickupCount, setPickupCount] = useState(0),[health, setHealth] = useState('Checking API…'),[inquiries, setInquiries] = useState([]);
  const user = session?.user;const menus = user?.role === 'organisation' ? [{ name: 'Dashboard', icon: '🏠' }, { name: 'Organization Inbox', icon: '📦' }, { name: 'My Profile', icon: '👤' }] : [...BASIC_MENU, ...(user?.role === 'admin' ? [{ name: 'Organization Inbox', icon: '📦' }] : [])];
  function go(name) {setActive(name);if (window.innerWidth <= 750) setSidebarOpen(false);}
  useEffect(() => {api('/api/health').then(() => setHealth('Connected to FastAPI')).catch(() => setHealth('Backend offline — start port 8000'));}, []);
  useEffect(() => {if (!user) return;api('/api/auth/me').then((d) => {if (d?.user?.id !== user.id) throw new Error('Wrong session');}).catch(() => {setSession(null);setLocalSession(null);});}, [user?.id]);
  useEffect(() => {if (!user) return;api('/api/items/mine').then((d) => setItems(d.items || [])).catch(() => {});api('/api/pickups/mine').then((d) => setPickupCount(d.pickups?.length || 0)).catch(() => {});api('/api/marketplace/inquiries').then((d) => setInquiries(d.inquiries || [])).catch(() => {});}, [user?.id, active]);
  function logout() {api('/api/auth/logout', { method: 'POST' }).catch(() => {});setSession(null);setLocalSession(null);navigate('/login');}
  return <div className={`dashboard-page ${sidebarOpen ? 'sidebar-open' : 'sidebar-collapsed'}`}>
   {t(sidebarOpen && <button className="sidebar-backdrop" aria-label={t("Close sidebar")} onClick={() => setSidebarOpen(false)} />)}
   <aside id="dashboard-sidebar" className="dashboard-sidebar"><Link to="/" className="dashboard-logo">{t("ReVive") + " "}<span>{t("AI ♻")}</span></Link><p className="sidebar-heading">{t("MAIN MENU")}</p>
     <nav className="sidebar-menu" aria-label={t("Dashboard navigation")}>{t(menus.map((m) => <button key={m.name} type="button" className={`sidebar-link ${active === m.name ? 'active' : ''}`} onClick={() => go(m.name)}><span>{t(m.icon)}</span>{t(m.name)}</button>))}</nav>
     <div className="sidebar-bottom"><div className="sidebar-help"><span>🌿</span><h4>{t("Make a Difference!")}</h4><p>{t("Reuse, Repair, Donate, Recycle or Resell responsibly.")}</p></div><button className="sidebar-logout" style={{ border: 'none', background: 'transparent', cursor: 'pointer', width: '100%', textAlign: 'left' }} onClick={user ? logout : () => navigate('/login')}>{t(user ? '↪ Sign Out' : '↪ Sign In')}</button><Link to="/" className="sidebar-logout">{t("← Back to Home")}</Link></div>
   </aside>
   <main className="dashboard-main"><header className="dashboard-navbar"><div className="dashboard-nav-left"><button className="sidebar-toggle" aria-label={t("Toggle menu")} aria-controls="dashboard-sidebar" aria-expanded={sidebarOpen} onClick={() => setSidebarOpen((p) => !p)}>☰</button><div><h2>{t(active)}</h2><p>{t(health)}</p></div></div><div className="dashboard-user"><span className="notification-icon">🌱</span><div className="user-avatar">{t(user?.name?.slice(0, 1)?.toUpperCase() || 'G')}</div><div className="user-details"><h4>{t(user?.name || 'Guest Demo')}</h4><p>{t(user?.role || 'Guest')}</p></div></div></header>
   {t(active === 'Dashboard' ? <div className="dashboard-content"><section className="dashboard-welcome"><div><p className="welcome-label">{t("YOUR SMART SUSTAINABILITY JOURNEY")}</p><h1>{t("Give every item a second life 🌱")}</h1><p>{t("One photograph can lead to five intelligent choices — and an actual next step.")}</p><button className="welcome-button" onClick={() => go('Smart Revive')}>{t("Start Smart Revive →")}</button></div><div className="welcome-illustration">🌱</div></section>
     <div className="dashboard-stats"><div className="stat-card"><span className="stat-icon green">📦</span><div><p>{t("My saved items")}</p><h2>{t(items.length)}</h2></div></div><div className="stat-card"><span className="stat-icon blue">🚚</span><div><p>{t("Pickup requests")}</p><h2>{t(pickupCount)}</h2></div></div><div className="stat-card"><span className="stat-icon orange">🏷️</span><div><p>{t("Possible actions")}</p><h2>5</h2></div></div><div className="stat-card"><span className="stat-icon purple">🧠</span><div><p>{t("AI + local matching")}</p><h2>{t("R1 / R2")}</h2></div></div></div>
     <section className="dashboard-section"><div className="section-heading"><h2>{t("Quick Actions")}</h2><p>{t("Choose a sustainability activity")}</p></div><div className="quick-actions">{t([['✨', 'Smart Item Journey', 'Upload an item, analyze and choose a safe option.', 'Smart Revive'], ['🔍', 'Browse Resale Listings', 'Discover reusable goods and contact sellers.', 'Browse Items'], ['🚚', 'Track Pickups', 'See request status and download donation receipts.', 'My Pickups'], ['🌱', 'My Impact', 'Confirm completed actions and track your impact.', 'My Impact']].map(([icon, title, desc, target]) => <button className="action-card" onClick={() => go(target)} key={title}><div className="action-icon">{t(icon)}</div><h3>{t(title)}</h3><p>{t(desc)}</p><span>{t("Open →")}</span></button>))}</div></section>
     {t(user?.role === 'organisation' && <button className="welcome-button" onClick={() => go('Organization Inbox')}>{t("Open demo organization inbox →")}</button>)}
     {t(!user && <div className="phase-status">{t("Guest demo allows viewing.") + " "}<Link to="/login">{t("Sign in")}</Link>{" " + t("to create pickup requests, post listings or save items. The sandbox demo accounts are listed in README.")}</div>)}
     <section className="impact-banner"><div><h2>{t("🌍 From recommendation to real action")}</h2><p>{t("R1 recognition · R2 pickup workflow · R3 impact and rewards · R4 access protection · R5 languages and accessibility")}</p></div><span>♻️</span></section></div> :
      active === 'Smart Revive' ? <div className="dashboard-content"><ReviveWorkbench onNavigate={go} /></div> :
      active === 'Browse Items' ? <div className="dashboard-content"><Marketplace onNavigate={go} /></div> :
      active === 'My Resale Listings' ? <div className="dashboard-content"><Marketplace mine onNavigate={go} /></div> :
      active === 'My Pickups' ? <div className="dashboard-content">{t(user ? <PickupPanel /> : <div className="phase-panel">{t("Please") + " "}<Link to="/login">{t("log in")}</Link>{" " + t("to see your requests.")}</div>)}</div> :
      active === 'Organization Inbox' ? <div className="dashboard-content"><PickupPanel organisation /></div> :
      ['My Impact', 'Leaderboard', 'Monthly Reports'].includes(active) ? <div className="dashboard-content">{t(user?.role === 'user' ? <ImpactPanel key={active} view={active} /> : <div className="phase-panel">{t("Please") + " "}<Link to="/login">{t("log in as a household user")}</Link>{" " + t("to access impact records.")}</div>)}</div> :
      active === 'My Profile' ? <div className="dashboard-content"><div className="phase-panel"><h2>{t("My Profile")}</h2>{t(user ? <><p><strong>{t("Name:")}</strong> {t(user.name)}</p><p><strong>{t("Email:")}</strong> {t(user.email)}</p><p><strong>{t("Role:")}</strong> {t(user.role)}</p><h3>{t("Resale inquiries from buyers")}</h3>{t(inquiries.length ? inquiries.map((i) => <p key={i.id}><b>{t(i.title)}</b> – {t(i.buyer)}: {t(i.message)}</p>) : <p>{t("No inquiries received yet.")}</p>)}</> : <p><Link to="/register">{t("Register")}</Link>{" " + t("or") + " "}<Link to="/login">{t("log in")}</Link>{" " + t("to see your profile.")}</p>)}</div></div> : null)}
   </main>
 </div>;
}
