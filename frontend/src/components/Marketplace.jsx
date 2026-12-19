import React, {useEffect,useState} from 'react';
import { api,assetUrl,getSession } from '../lib/api';
import './Phase2.css';
export default function Marketplace({mine=false,onNavigate}) {
 const [items,setItems]=useState([]),[q,setQ]=useState(''),[category,setCategory]=useState('All'),[error,setError]=useState(''),[busy,setBusy]=useState(false);
 const [enquiry,setEnquiry]=useState({});const [sent,setSent]=useState('');
 async function load(){setBusy(true);try{const p=mine?'/api/marketplace/mine':'/api/marketplace/listings';const d=await api(p);setItems(d.listings||[]);}catch(e){setError(e.message)}finally{setBusy(false)}}
 useEffect(()=>{load()},[mine]);
 const filtered=items.filter(i=>(category==='All'||i.category===category)&&[i.title,i.description,i.general_area].join(' ').toLowerCase().includes(q.toLowerCase()));
 async function contact(id){if(!getSession()){setError('Please log in to send an in-app message.');return;}
   try{await api(`/api/marketplace/listings/${id}/interest`,{method:'POST',body:{message:enquiry[id]||'I am interested in this item. Please contact me through the application.'}});setSent(`Enquiry sent for listing #${id}.`);}catch(e){setError(e.message)}}
 async function close(id){try{await api(`/api/marketplace/listings/${id}/close`,{method:'PATCH'});load();}catch(e){setError(e.message)}}
 return <div className="phase-page"><div className="phase-head"><div><span className="phase-eyebrow">SMART CIRCULAR MARKETPLACE</span><h1>{mine?'My Resale Listings':'Browse & Reuse Items'}</h1><p>Browse simulated resale items. Contact sellers through in-app enquiries; no live money transactions.</p></div><button className="phase-button" onClick={()=>onNavigate?.('Smart Revive')}>+ List an Item</button></div>
  <div className="phase-panel"><div className="phase-grid"><label>Search<input value={q} placeholder="Name, description or city" onChange={e=>setQ(e.target.value)} /></label><label>Category<select value={category} onChange={e=>setCategory(e.target.value)}>{['All','Electronics','Furniture','Clothing','Books','Plastic','Glass','Metal','Paper','Home Essentials','Other'].map(x=><option key={x}>{x}</option>)}</select></label></div></div>
  {error&&<p className="phase-status error">{error}</p>}{sent&&<p className="phase-status success">{sent}</p>}
  {busy&&<p>Loading listings…</p>}{!busy&&!filtered.length&&<div className="phase-panel"><p>No listings found. Start in Smart Revive and choose the Resale action for a suitable item.</p></div>}
  <div className="phase-cards">{filtered.map(item=><article className="phase-card" key={item.id}>{item.image_url&&<img src={assetUrl(item.image_url)} alt={item.title}/>}<span className="phase-eyebrow">{item.category} · {item.condition}</span><h3>{item.title}</h3><h2>₹{Number(item.price).toLocaleString('en-IN')} <small>demo price</small></h2><p>{item.description}</p><p>📍 {item.general_area} · Seller: {item.seller||'You'}</p><p>{Object.entries(item.specs||{}).filter(([,v])=>v).map(([k,v])=>`${k.replaceAll('_',' ')}: ${v}`).join(' · ')}</p>
  {mine?<button className="phase-secondary" onClick={()=>close(item.id)} disabled={item.status==='closed'}>Close listing</button>:<><label>Message to seller<input value={enquiry[item.id]||''} onChange={e=>setEnquiry(p=>({...p,[item.id]:e.target.value}))} placeholder="I am interested in your listing" /></label><button className="phase-button" onClick={()=>contact(item.id)}>Send in-app enquiry</button></>}</article>)}</div>
 </div>
}
