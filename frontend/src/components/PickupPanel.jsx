import React,{useEffect,useState} from 'react';
import {api,receiptDownload} from '../lib/api';
import './Phase2.css';
export default function PickupPanel({organisation=false}){
 const [rows,setRows]=useState([]),[error,setError]=useState(''),[info,setInfo]=useState(''),[busy,setBusy]=useState(false);
 async function load(){setBusy(true);setError('');try{const d=await api(organisation?'/api/pickups/inbox':'/api/pickups/mine');setRows(d.pickups||[]);}catch(e){setError(e.message);}finally{setBusy(false)}}
 useEffect(()=>{load()},[organisation]);
 async function update(id,status){setError('');try{await api(`/api/pickups/${id}/status`,{method:'PATCH',body:{status}});setInfo(`Pickup #${id} marked ${status}.`);load();}catch(e){setError(e.message)}}
 async function download(id){try{await receiptDownload(id);}catch(e){setError(e.message)}}
 return <div className="phase-page"><div className="phase-head"><div><span className="phase-eyebrow">R2 PICKUP PROCESS</span><h1>{organisation?'Organization Inbox':'My Pickup Requests'}</h1><p>{organisation?'Accept and complete only your assigned simulated partner requests.':'Track your saved requests and download donation receipts after completion.'}</p></div><button className="phase-secondary" onClick={load}>Refresh</button></div>
 {error&&<p className="phase-status error">{error}</p>}{info&&<p className="phase-status success">{info}</p>}{busy&&<p>Loading…</p>}
 {!busy&&!rows.length&&<div className="phase-panel"><p>No pickup requests yet. Go to Smart Revive → Donate, Repair or Recycle to create one.</p></div>}
 <div className="phase-cards">{rows.map(p=><section className="phase-card" key={p.id}><span className="phase-eyebrow">REQUEST #{p.id} · {p.action}</span><h3>{p.item_name}</h3><p>Partner: {p.organization_name}</p><p>Area: {p.area} · {p.category}</p><p>Status: <strong>{p.status.toUpperCase()}</strong></p><p>Requested: {p.requested_at}</p>
 {p.organisation_user_id==null&&<p className="phase-status">External OSM location: not contacted; this is only a saved local request.</p>}
 {organisation&&p.status==='requested'&&<div className="phase-btn-row"><button className="phase-button" onClick={()=>update(p.id,'accepted')}>Accept</button><button className="phase-secondary" onClick={()=>update(p.id,'rejected')}>Reject</button></div>}
 {organisation&&p.status==='accepted'&&<button className="phase-button" onClick={()=>update(p.id,'completed')}>Mark completed</button>}
 {p.status==='completed'&&p.action==='DONATE'&&<button className="phase-secondary" onClick={()=>download(p.id)}>Download donation receipt (PDF)</button>}
 </section>)}</div>
 </div>
}
