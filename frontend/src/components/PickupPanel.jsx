import { useLanguage, useSpeakAlert } from "../lib/i18n";import React, { useEffect, useState } from 'react';
import { api, receiptDownload } from '../lib/api';
import './Phase2.css';
export default function PickupPanel({ organisation = false }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const [rows, setRows] = useState([]),[error, setError] = useState(''),[info, setInfo] = useState(''),[busy, setBusy] = useState(false);
  useSpeakAlert(error);
  async function load() {setBusy(true);setError('');try {const d = await api(organisation ? '/api/pickups/inbox' : '/api/pickups/mine');setRows(d.pickups || []);} catch (e) {setError(e.message);} finally {setBusy(false);}}
  useEffect(() => {load();}, [organisation]);
  async function update(id, status) {setError('');try {await api(`/api/pickups/${id}/status`, { method: 'PATCH', body: { status } });setInfo(`Pickup #${id} marked ${status}.`);load();} catch (e) {setError(e.message);}}
  async function download(id) {try {await receiptDownload(id);} catch (e) {setError(e.message);}}
  return <div className="phase-page"><div className="phase-head"><div><span className="phase-eyebrow">{t("R2 PICKUP PROCESS")}</span><h1>{t(organisation ? 'Organization Inbox' : 'My Pickup Requests')}</h1><p>{t(organisation ? 'Accept and complete only your assigned simulated partner requests.' : 'Track your saved requests and download donation receipts after completion.')}</p></div><button className="phase-secondary" onClick={load}>{t("Refresh")}</button></div>
 {t(error && <p className="phase-status error">{errorText(error)}</p>)}{t(info && <p className="phase-status success">{t(info)}</p>)}{t(busy && <p>{t("Loading…")}</p>)}
 {t(!busy && !rows.length && <div className="phase-panel"><p>{t("No pickup requests yet. Go to Smart Revive → Donate, Repair or Recycle to create one.")}</p></div>)}
 <div className="phase-cards">{t(rows.map((p) => <section className="phase-card" key={p.id}><span className="phase-eyebrow">{t("REQUEST #")}{t(p.id)} · {t(p.action)}</span><h3>{t(p.item_name)}</h3><p>{t("Partner:") + " "}{t(p.organization_name)}</p><p>{t("Area:") + " "}{t(p.area)} · {t(p.category)}</p><p>{t("Status:") + " "}<strong>{t(p.status.toUpperCase())}</strong></p><p>{t("Requested:") + " "}{t(p.requested_at)}</p>
 {t(p.organisation_user_id == null && <p className="phase-status">{t("External OSM location: not contacted; this is only a saved local request.")}</p>)}
 {t(organisation && p.status === 'requested' && <div className="phase-btn-row"><button className="phase-button" onClick={() => update(p.id, 'accepted')}>{t("Accept")}</button><button className="phase-secondary" onClick={() => update(p.id, 'rejected')}>{t("Reject")}</button></div>)}
 {t(organisation && p.status === 'accepted' && <button className="phase-button" onClick={() => update(p.id, 'completed')}>{t("Mark completed")}</button>)}
 {t(p.status === 'completed' && p.action === 'DONATE' && <button className="phase-secondary" onClick={() => download(p.id)}>{t("Download donation receipt (PDF)")}</button>)}
 </section>))}</div>
 </div>;
}
