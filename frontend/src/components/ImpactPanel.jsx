import { useLanguage, useSpeakAlert } from "../lib/i18n";import React, { useEffect, useState } from 'react';
import { api } from '../lib/api';
import './ImpactPanel.css';

const monthNow = () => {const parts = new Intl.DateTimeFormat('en-IN', { year: 'numeric', month: '2-digit', timeZone: 'Asia/Kolkata' }).formatToParts(new Date());return parts.find((p) => p.type === 'year').value + '-' + parts.find((p) => p.type === 'month').value;};
const labels = { REUSE: 'Reuse', REPAIR: 'Repair', DONATE: 'Donate', RECYCLE: 'Recycle' };
const num = (v) => Number(v).toLocaleString('en-IN', { maximumFractionDigits: 3 });
const keyOf = (r) => r.source + ':' + r.source_id;

function RecordForm({ record, data, onSave, busy }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const choices = data.materials_by_category[record.category] || data.materials;
  const [material, setMaterial] = useState(choices[0] || 'Unknown');
  const [weight, setWeight] = useState('');
  const [checked, setChecked] = useState(false);
  return <form className="r3-record" onSubmit={(e) => {e.preventDefault();onSave({ source: record.source, source_id: record.source_id, weight_kg: Number(weight), material, confirmed: true });}}>
    <div><strong>{t(record.item_name)}</strong><p>{t(record.category)} · {t(labels[record.action])} · {t(record.source === 'pickup' ? 'Partner completed (sandbox)' : 'Saved reuse item')}</p></div>
    <div className="r3-fields">
      <label>{t("Item weight (kg)")}<input type="number" min="0.001" max="1000" step="any" required value={weight} onChange={(e) => setWeight(e.target.value)} placeholder={t("e.g. 0.5")} /></label>
      <label>{t("Material")}<select value={material} onChange={(e) => setMaterial(e.target.value)}>{t(choices.map((m) => <option key={m} value={m}>{t(m)}</option>))}</select></label>
    </div>
    <label className="r3-check"><input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} required />{t(record.source === 'item' ? 'I have actually reused this item and confirm its approximate weight.' : 'I confirm this item’s approximate weight and material.')}</label>
    <button type="submit" className="phase-button" disabled={busy || !checked || !weight}>{t(record.source === 'item' ? 'Confirm reuse and earn points' : 'Record environmental estimate')}</button>
  </form>;
}

export default function ImpactPanel({ view = 'My Impact' }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const [data, setData] = useState(null),[leaders, setLeaders] = useState(null);
  const [month, setMonth] = useState(monthNow),[error, setError] = useState(''),[notice, setNotice] = useState('');
  useSpeakAlert(error);
  const [busy, setBusy] = useState(false);
  async function reload() {
    const [d, l] = await Promise.all([api('/api/impact/mine?month=' + encodeURIComponent(month)), api('/api/impact/leaderboard')]);
    setData(d);setLeaders(l);
  }
  useEffect(() => {setError('');setData(null);let live = true;
    Promise.all([api('/api/impact/mine?month=' + encodeURIComponent(month)), api('/api/impact/leaderboard')]).
    then(([d, l]) => {if (live) {setData(d);setLeaders(l);}}).catch((e) => {if (live) setError(e.message);});
    return () => {live = false;};
  }, [month]);
  async function save(payload) {
    setBusy(true);setError('');setNotice('');
    try {await api('/api/impact/record', { method: 'POST', body: payload });await reload();setNotice('Impact recorded successfully. Your totals are updated.');}
    catch (e) {setError(e.message);} finally {setBusy(false);}
  }
  async function pdf() {
    setBusy(true);setError('');
    try {const response = await api('/api/impact/report?month=' + encodeURIComponent(month));const blob = await response.blob();const url = URL.createObjectURL(blob);const a = document.createElement('a');a.href = url;a.download = 'revive-impact-' + month + '.pdf';a.click();setTimeout(() => URL.revokeObjectURL(url), 30000);}
    catch (e) {setError(e.message);} finally {setBusy(false);}
  }
  return <div className="r3-page">
    <header className="r3-heading"><div><h1>{t(view)}</h1><p>{t(view === 'Leaderboard' ? 'Compare community reward points.' : view === 'Monthly Reports' ? 'Your environmental contribution, month by month.' : 'See what your completed actions have achieved.')}</p></div></header>
    {t(error && <div className="phase-status error" role="alert">{errorText(error)} <button type="button" onClick={() => reload().catch((e) => setError(e.message))}>{t("Retry")}</button></div>)}
    {t(notice && <div className="phase-status success" role="status">{t(notice)}</div>)}
    {t(!data && !error && <p role="status">{t("Loading your impact…")}</p>)}
    {t(data && view === 'Leaderboard' && <section className="r3-card"><h2>{t("Community leaderboard")}</h2><p>{t("Your rank:") + " "}{t(leaders?.your_rank || 'Not ranked yet')} · {t(data.badge)}</p>
      {t(leaders?.leaders.length ? leaders.leaders.map((r) => <div key={r.rank} className={'r3-rank ' + (r.is_you ? 'r3-you' : '')}><strong>#{t(r.rank)}</strong><div><b>{t(r.name)}</b><p>{t(r.badge)}</p></div><strong>{t(num(r.points))}{" " + t("pts")}</strong></div>) : <p>{t("No completed actions yet.")}</p>)}
      <p className="r3-note">{t("Members are displayed with aliases, not their email addresses.")}</p></section>)}
    {t(data && view !== 'Leaderboard' && <>
      {t(view === 'Monthly Reports' && <div className="r3-toolbar"><label>{t("Report month") + " "}<input type="month" value={month} onChange={(e) => {if (e.target.value) setMonth(e.target.value);}} /></label><button disabled={busy} className="phase-button" onClick={pdf}>{t("Download PDF report")}</button></div>)}
      <div className="r3-stats">{t([
        ['🌿', 'Estimated CO₂e avoided', num((view === 'Monthly Reports' ? data.monthly : data.lifetime).co2_kg) + ' kg'],
        ['♻️', 'Estimated waste diverted', num((view === 'Monthly Reports' ? data.monthly : data.lifetime).waste_kg) + ' kg'],
        ['🏆', 'Reward points', num((view === 'Monthly Reports' ? data.monthly : data.lifetime).points)],
        ['📦', 'Completed actions', num((view === 'Monthly Reports' ? data.monthly : data.lifetime).completed)]].
        map(([icon, label, value]) => <div className="r3-stat" key={label}><span aria-hidden="true">{t(icon)}</span><p>{t(label)}</p><h2>{t(value)}</h2></div>))}</div>
      <p className="r3-note">{t("Estimates exclude actions without known weights or carbon factors. Missing estimates:") + " "}{t((view === 'Monthly Reports' ? data.monthly : data.lifetime).missing_co2)}{t(". These are scenario estimates, not verified offsets.")}</p>
      {t(view === 'My Impact' && <section className="r3-card"><h2>🏅 {t(data.badge)}</h2><p>{t("Reuse 30 · Repair 50 · Donate 40 · Recycle 20 points. Resale listings do not earn points because the current flow does not confirm a sale.")}</p><h3>{t("Record a completed action")}</h3>
        {t(data.pending.length ? data.pending.map((r) => <RecordForm key={keyOf(r)} record={r} data={data} onSave={save} busy={busy} />) : <p>{t("No actions awaiting confirmation. Save a reuse item in Smart Revive or complete a pickup through the organization inbox.")}</p>)}</section>)}
      <section className="r3-card"><h2>{t(view === 'Monthly Reports' ? 'Monthly activity' : 'Lifetime action breakdown')}</h2>
        {t(Object.entries((view === 'Monthly Reports' ? data.monthly : data.lifetime).by_action).map(([action, n]) => <div className="r3-bar-row" key={action}><span>{t(labels[action])}</span><div className="r3-bar-track"><div style={{ width: n / Math.max(1, ...Object.values((view === 'Monthly Reports' ? data.monthly : data.lifetime).by_action)) * 100 + '%' }} /></div><b>{t(n)}</b></div>))}
        {t(view === 'Monthly Reports' && <><h3>{t("Completed records")}</h3>{t(data.history.length ? data.history.map((r) => <div className="r3-record" key={keyOf(r)}><b>{t(r.item_name)} · {t(labels[r.action])}</b><p>{t("Weight:") + " "}{t(r.weight_kg == null ? 'Not entered' : num(r.weight_kg) + ' kg')}{" " + t("· CO₂e:") + " "}{t(r.co2_kg == null ? 'Unknown' : num(r.co2_kg) + ' kg')} · {t(r.points)}{" " + t("points")}</p></div>) : <p>{t("No completed actions this month.")}</p>)}</>)}
      </section>
      <section className="r3-card"><h2>{t("How we estimate impact")}</h2><p>{t("Weight × material-specific factor. WARM uses a landfill baseline; reuse, repair and donation have a 50% scenario discount. Textile factors use a separate WRAP reference. The user supplies approximate weight; model assumptions are documented in the repository.")}</p><div className="r3-source-links"><a href={data.sources[0]} target="_blank" rel="noreferrer">{t("EPA WARM v16 factors ↗")}</a><a href={data.sources[1]} target="_blank" rel="noreferrer">{t("WRAP textile reference ↗")}</a></div></section>
    </>)}
  </div>;
}
