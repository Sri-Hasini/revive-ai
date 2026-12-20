import { useLanguage, useSpeakAlert } from "../lib/i18n";import React, { useEffect, useState } from 'react';
import { api, assetUrl, getSession } from '../lib/api';
import './Phase2.css';
export default function Marketplace({ mine = false, onNavigate }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const [items, setItems] = useState([]),[q, setQ] = useState(''),[category, setCategory] = useState('All'),[error, setError] = useState(''),[busy, setBusy] = useState(false);
  const [enquiry, setEnquiry] = useState({});const [sent, setSent] = useState('');
  useSpeakAlert(error);
  async function load() {setBusy(true);try {const p = mine ? '/api/marketplace/mine' : '/api/marketplace/listings';const d = await api(p);setItems(d.listings || []);} catch (e) {setError(e.message);} finally {setBusy(false);}}
  useEffect(() => {load();}, [mine]);
  const filtered = items.filter((i) => (category === 'All' || i.category === category) && [i.title, i.description, i.general_area].join(' ').toLowerCase().includes(q.toLowerCase()));
  async function contact(id) {if (!getSession()) {setError('Please log in to send an in-app message.');return;}
    try {await api(`/api/marketplace/listings/${id}/interest`, { method: 'POST', body: { message: enquiry[id] || 'I am interested in this item. Please contact me through the application.' } });setSent(`Enquiry sent for listing #${id}.`);} catch (e) {setError(e.message);}}
  async function close(id) {try {await api(`/api/marketplace/listings/${id}/close`, { method: 'PATCH' });load();} catch (e) {setError(e.message);}}
  return <div className="phase-page"><div className="phase-head"><div><span className="phase-eyebrow">{t("SMART CIRCULAR MARKETPLACE")}</span><h1>{t(mine ? 'My Resale Listings' : 'Browse & Reuse Items')}</h1><p>{t("Browse simulated resale items. Contact sellers through in-app enquiries; no live money transactions.")}</p></div><button className="phase-button" onClick={() => onNavigate?.('Smart Revive')}>{t("+ List an Item")}</button></div>
  <div className="phase-panel"><div className="phase-grid"><label>{t("Search")}<input value={q} placeholder={t("Name, description or city")} onChange={(e) => setQ(e.target.value)} /></label><label>{t("Category")}<select value={category} onChange={(e) => setCategory(e.target.value)}>{t(['All', 'Electronics', 'Furniture', 'Clothing', 'Books', 'Plastic', 'Glass', 'Metal', 'Paper', 'Home Essentials', 'Other'].map((x) => <option key={x} value={x}>{t(x)}</option>))}</select></label></div></div>
  {t(error && <p className="phase-status error">{errorText(error)}</p>)}{t(sent && <p className="phase-status success">{t(sent)}</p>)}
  {t(busy && <p>{t("Loading listings…")}</p>)}{t(!busy && !filtered.length && <div className="phase-panel"><p>{t("No listings found. Start in Smart Revive and choose the Resale action for a suitable item.")}</p></div>)}
  <div className="phase-cards">{t(filtered.map((item) => <article className="phase-card" key={item.id}>{t(item.image_url && <img src={assetUrl(item.image_url)} alt={t(item.title)} />)}<span className="phase-eyebrow">{t(item.category)} · {t(item.condition)}</span><h3>{t(item.title)}</h3><h2>₹{t(Number(item.price).toLocaleString('en-IN'))} <small>{t("demo price")}</small></h2><p>{t(item.description)}</p><p>📍 {t(item.general_area)}{" " + t("· Seller:") + " "}{t(item.seller || 'You')}</p><p>{t(Object.entries(item.specs || {}).filter(([, v]) => v).map(([k, v]) => `${t(k.replaceAll('_', ' '))}: ${v}`).join(' · '))}</p>
  {t(mine ? <button className="phase-secondary" onClick={() => close(item.id)} disabled={item.status === 'closed'}>{t("Close listing")}</button> : <><label>{t("Message to seller")}<input value={enquiry[item.id] || ''} onChange={(e) => setEnquiry((p) => ({ ...p, [item.id]: e.target.value }))} placeholder={t("I am interested in your listing")} /></label><button className="phase-button" onClick={() => contact(item.id)}>{t("Send in-app enquiry")}</button></>)}</article>))}</div>
 </div>;
}
