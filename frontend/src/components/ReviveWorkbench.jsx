import React, { useEffect, useMemo, useState } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle } from 'react-leaflet';
import L from 'leaflet';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';
import 'leaflet/dist/leaflet.css';
import { api, getSession, assetUrl } from '../lib/api';
import './Phase2.css';
L.Icon.Default.mergeOptions({iconUrl: markerIcon, shadowUrl: markerShadow, iconRetinaUrl: markerIcon});

const CATEGORIES=['Electronics','Furniture','Clothing','Books','Plastic','Glass','Metal','Paper','Home Essentials','Other'];
const ALL_ACTIONS=['REUSE','REPAIR','DONATE','RECYCLE','RESALE'];
const QUESTIONS={
  Electronics:[{key:'working',label:'Does it switch on and work safely?',options:['yes','no','unknown']},{key:'fault',label:'What is the main issue?',options:['none','battery','screen','power','other','unknown']}],
  Furniture:[{key:'stable',label:'Is the furniture structurally stable?',options:['yes','no','unknown']},{key:'damage',label:'What kind of damage?',options:['none','scratches','loose joints','broken part','other']}],
  Clothing:[{key:'wearable',label:'Is it clean and wearable?',options:['yes','no','unknown']}],
  Books:[{key:'readable',label:'Are pages readable and mostly complete?',options:['yes','no','unknown']}],
  'Home Essentials':[{key:'safe',label:'Is the item safe and functional to use?',options:['yes','no','unknown']}],
};
const CONDITIONS=['excellent','good','fair','poor','unknown'];
const RESALE_FIELDS={Electronics:['brand','model','age_years','storage_or_capacity','battery_health','accessories'],Furniture:['material','dimensions','age_years','damage_details'],Clothing:['brand','size','fabric','wear_details'],Books:['title','author','edition','language'],Plastic:['material_type','dimensions'],Glass:['type','dimensions'],Metal:['metal_type','weight_kg'],Paper:['type','quantity'],'Home Essentials':['brand','material','dimensions','age_years'],Other:['brand','size','details']};
const ACTION_ICONS={REUSE:'🔄',REPAIR:'🔧',DONATE:'🎁',RECYCLE:'♻️',RESALE:'🏷️'};
const label=k=>k.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
function Status({text,kind='info'}){return text?<div className={`phase-status ${kind}`} role="status">{text}</div>:null;}

export default function ReviveWorkbench({onNavigate}) {
  const [category,setCategory]=useState('Electronics');
  const [mode,setMode]=useState('single');
  const [photo,setPhoto]=useState(null);
  const [preview,setPreview]=useState('');
  const [objects,setObjects]=useState([]);
  const [selectedIndex,setSelectedIndex]=useState(0);
  const [manualName,setManualName]=useState('');
  const [condition,setCondition]=useState('unknown');
  const [answers,setAnswers]=useState({});
  const [preferred,setPreferred]=useState('');
  const [notes,setNotes]=useState('');
  const [busy,setBusy]=useState('');
  const [error,setError]=useState('');
  const [analysisNote,setAnalysisNote]=useState('');
  const [result,setResult]=useState(null);
  const [chosen,setChosen]=useState('');
  const [coords,setCoords]=useState(null);
  const [radius,setRadius]=useState(10000);
  const [orgs,setOrgs]=useState([]);
  const [selectedOrg,setSelectedOrg]=useState(null);
  const [pickupArea,setPickupArea]=useState('');
  const [pickupResult,setPickupResult]=useState(null);
  const [listing,setListing]=useState({price:'',description:'',general_area:'',specs:{}});
  const [listingResult,setListingResult]=useState('');
  const active=objects[selectedIndex];
  const actualCategory=active?.category || category;
  const itemName=manualName || active?.item_name || '';
  const relevantQuestions=QUESTIONS[actualCategory] || [];
  const signedIn=!!getSession()?.access_token;
  const placeType=chosen==='REPAIR'?'repair':chosen==='DONATE'?'donate':actualCategory==='Electronics'?'e_waste':'recycle';
  const eligibleActions=result?.eligibility || {};
  const activeAction=chosen || result?.recommended_action;
  const photoDisplay=photo ? photo.name : '';
  useEffect(()=>()=>{if(preview)URL.revokeObjectURL(preview);},[preview]);
  function choosePhoto(file){setPhoto(file||null);setPreview(old=>{if(old)URL.revokeObjectURL(old);return file?URL.createObjectURL(file):'';});setObjects([]);setResult(null);setError('');setAnalysisNote('');setSelectedIndex(0);setManualName('');setCondition('unknown');}
  function pickItem(i){setSelectedIndex(i);setManualName('');setCondition(objects[i]?.condition||'unknown');setAnswers({});setResult(null);setChosen('');setOrgs([]);setSelectedOrg(null);setPickupResult(null);setListingResult('');}
  async function analyze(){if(!photo){setError('Please select a photo first.');return;}setBusy('analyzing');setError('');setResult(null);try{
    const fd=new FormData();fd.append('file',photo);fd.append('category',category);fd.append('mode',mode);
    const data=await api('/api/ai/analyze',{method:'POST',body:fd});
    setObjects(data.objects||[]);setSelectedIndex(0);setCondition(data.objects?.[0]?.condition||'unknown');setAnalysisNote('Real Gemini photo analysis completed. Confirm the estimated item condition and answers before deciding.');
    if(!data.objects?.length)setError('No distinguishable item was found. You can enter an item name manually.');
  }catch(e){setError(e.message);setAnalysisNote('Manual mode available below; it uses your own item details, not automatic photo recognition.');}finally{setBusy('');}}
  async function recommend(){setError('');setResult(null);if(!itemName.trim() || itemName.trim().length<2){setError('Enter the recognized or manual item name.');return;}
    if(['Electronics','Furniture','Clothing','Books','Home Essentials'].includes(actualCategory) && condition==='unknown') {setError('Select the item condition for this category.');return;}
    const missing=relevantQuestions.find(q=>!answers[q.key]);if(missing){setError(`Answer mandatory question: ${missing.label}`);return;}
    setBusy('recommending');try{const data=await api('/api/decisions/recommend',{method:'POST',body:{item_name:itemName,category:actualCategory,condition,answers,desired_action:preferred||null,optional_notes:notes}});
      setResult(data);setChosen(data.recommended_action);setSelectedOrg(null);setOrgs([]);setPickupResult(null);setListingResult('');}
    catch(e){setError(e.message);}finally{setBusy('');}}
  function enableLocation(){setError('');if(!navigator.geolocation){setError('Geolocation is not supported; enter latitude/longitude manually below.');return;}
    if(!window.confirm('Allow ReVive AI to request your approximate location? You can decline and enter coordinates manually.'))return;
    navigator.geolocation.getCurrentPosition(pos=>setCoords({lat:+pos.coords.latitude.toFixed(6),lon:+pos.coords.longitude.toFixed(6)}),()=>setError('Location permission denied. Enter coordinates manually below.'),{timeout:12000,enableHighAccuracy:false});}
  async function searchOrgs(){if(!coords || !Number.isFinite(+coords.lat)||!Number.isFinite(+coords.lon)){setError('Enable location or enter valid latitude and longitude.');return;}
    setBusy('places');setError('');setOrgs([]);setSelectedOrg(null);
    try{const p=new URLSearchParams({lat:String(coords.lat),lon:String(coords.lon),radius:String(radius),type:placeType,category:actualCategory});
      const data=await api('/api/organizations/nearby?'+p);setOrgs(data.organizations||[]);
      if(!data.count)setError('No matching OSM locations found at this radius. Try 25–100 km. This is not a list of verified accepting partners.');}
    catch(e){setError(e.message);}finally{setBusy('');}}
  async function createPickup(demo=false){if(!signedIn){setError('Please log in as a user to request a pickup.');return;}
    if(!pickupArea.trim()){setError('Enter an approximate pickup city/area (not your full home address).');return;}
    if(!demo&&!selectedOrg){setError('Select an organization on the map, or choose the simulated partner demo.');return;}
    setBusy('pickup');setError('');try{const data=await api('/api/pickups',{method:'POST',body:{item_name:itemName,category:actualCategory,action:chosen,organization_name:demo?'Demo Partner (simulated)':selectedOrg.name,organization_source:demo?null:selectedOrg.source_url,area:pickupArea,demo_partner:demo}});
      setPickupResult(data);}catch(e){setError(e.message);}finally{setBusy('');}}
  async function uploadPhotoForListing(){if(!photo)return null;const fd=new FormData();fd.append('file',photo);return (await api('/api/media/upload',{method:'POST',body:fd})).url;}
  async function publishListing(){if(!signedIn){setError('Sign in before publishing a resale listing.');return;}
    if(!result?.resale_suitable){setError('This item is not considered suitable for resale.');return;}
    if(!listing.description.trim()||!listing.general_area.trim()||listing.price==='' || Number(listing.price)<0){setError('Enter price, description and general location.');return;}
    setBusy('listing');setError('');try{const photoUrl=await uploadPhotoForListing();const data=await api('/api/marketplace/listings',{method:'POST',body:{title:itemName,category:actualCategory,condition,price:Number(listing.price),description:listing.description,general_area:listing.general_area,specs:listing.specs,image_url:photoUrl}});setListingResult(`Resale listing #${data.id} saved. No actual payment is processed.`);}
    catch(e){setError(e.message);}finally{setBusy('');}}
  async function saveItem(){if(!signedIn){setError('Sign in to save this item to your account.');return;}
    setBusy('saving');setError('');try{let image_url=null;if(photo)image_url=await uploadPhotoForListing();const data=await api('/api/items',{method:'POST',body:{name:itemName,category:actualCategory,condition,mode,selected_action:chosen,reason:result.reason,answers,image_url}});setAnalysisNote(`Item #${data.id} saved to your account.`);}catch(e){setError(e.message);}finally{setBusy('');}}
  return <div className="phase-page">
    <div className="phase-head"><div><span className="phase-eyebrow">REUSE · REPAIR · DONATE · RECYCLE · RESALE</span><h1>Smart Item Journey</h1><p>Upload once. Get an explainable recommendation and complete the next step.</p></div><span className="phase-pill">R1 + R2 • Phase 2</span></div>
    <section className="phase-panel"><div className="phase-title"><span className="phase-step">01</span><div><h2>Describe your image</h2><p>Choose a category and photo type before uploading.</p></div></div>
      <div className="phase-grid"><label>Item category <span className="required">*</span><select value={category} onChange={e=>{setCategory(e.target.value);setAnswers({});setResult(null);setObjects([]);setCondition('unknown');}}>{CATEGORIES.map(x=><option key={x}>{x}</option>)}</select></label>
      <label>What does the photo show? <span className="required">*</span><select value={mode} onChange={e=>{setMode(e.target.value);setObjects([]);setResult(null);}}><option value="single">One item (single)</option><option value="group">Multiple items (group photo)</option></select></label></div>
      <label className="phase-upload">📸 <strong>{photoDisplay || 'Choose a photo (JPG, PNG, WebP; max 5MB)'}</strong><input type="file" accept="image/png,image/jpeg,image/webp" onChange={e=>choosePhoto(e.target.files?.[0])} /></label>
      {preview && <img className="phase-preview" src={preview} alt="Selected household item" />}
      <div className="phase-btn-row"><button className="phase-button" disabled={busy==='analyzing'||!photo} onClick={analyze}>{busy==='analyzing'?'Analyzing photo…':'✨ Identify item with AI'}</button><span className="phase-subtle">Gemini API key + internet required for actual image identification.</span></div>
      {objects.length>0&&<><h3>Items identified {mode==='group'?`(${objects.length} types detected)`:''}</h3><div className="phase-object-grid">{objects.map((o,i)=><button key={i} className={`phase-object ${selectedIndex===i?'selected':''}`} onClick={()=>pickItem(i)}><strong>{o.item_name}</strong><span>{o.category} · {o.condition} · approx. {o.estimated_count} item(s)</span><small>Model confidence estimate: {Math.round(o.confidence*100)}%</small></button>)}</div><p className="phase-subtle">For group photos, select each detected item and repeat its questionnaire. Check that no items were missed.</p></>}
    </section>
    <section className="phase-panel"><div className="phase-title"><span className="phase-step">02</span><div><h2>Answer the essential questions</h2><p>Questions update automatically by item category. No unnecessary mandatory questions for plastic, glass, paper or metal.</p></div></div>
      <div className="phase-grid"><label>Item name (editable) <span className="required">*</span><input placeholder="e.g. Used laptop, wooden chair, plastic bottle" value={manualName || (active?.item_name||'')} onChange={e=>setManualName(e.target.value)} /></label>
        <label>Category being evaluated<input value={actualCategory} readOnly /></label></div>
      <div className="phase-grid">{['Electronics','Furniture','Clothing','Books','Home Essentials'].includes(actualCategory)?<label>Item condition <span className="required">*</span><select value={condition} onChange={e=>setCondition(e.target.value)}>{CONDITIONS.map(x=><option key={x} value={x}>{label(x)}</option>)}</select></label>:<label>Item condition (optional; AI estimate if available)<select value={condition} onChange={e=>setCondition(e.target.value)}>{CONDITIONS.map(x=><option key={x}>{label(x)}</option>)}</select></label>}
      {relevantQuestions.map(q=><label key={q.key}>{q.label} <span className="required">*</span><select value={answers[q.key]||''} onChange={e=>setAnswers(a=>({...a,[q.key]:e.target.value}))}><option value="">Choose an answer</option>{q.options.map(o=><option key={o} value={o}>{label(o)}</option>)}</select></label>)}</div>
      {!relevantQuestions.length&&<p className="phase-subtle">No extra mandatory questions are needed for this category. Check the photo and any safety concerns.</p>}
      <div className="phase-grid"><label>Preferred action (optional)<select value={preferred} onChange={e=>setPreferred(e.target.value)}><option value="">Let ReVive recommend the best option</option>{ALL_ACTIONS.map(a=><option key={a} value={a}>{label(a)}</option>)}</select></label><label>Do you have a specific idea or request? (optional)<textarea rows="2" value={notes} maxLength={500} placeholder="e.g. I'd prefer to sell if safe, or suggest a creative reuse idea" onChange={e=>setNotes(e.target.value)}/></label></div>
      <button className="phase-button" disabled={!!busy} onClick={recommend}>{busy==='recommending'?'Evaluating…':'🌿 Get my best options'}</button>
    </section>
    {error&&<Status text={error} kind="error"/>}{analysisNote&&<Status text={analysisNote}/>}
    {result && <section className="phase-panel"><div className="phase-title"><span className="phase-step">03</span><div><h2>AI-assisted decision</h2><p>Explainable rules combine your item condition, safety answers and preferences.</p></div></div>
      <div className="phase-highlight"><span>{ACTION_ICONS[result.recommended_action]} Suggested best path</span><h2>{label(result.recommended_action)}</h2><p>{result.reason}</p></div>
      <h3>Choose what you want to do</h3><div className="phase-action-grid">{ALL_ACTIONS.map(a=><button key={a} disabled={!eligibleActions[a]} className={`phase-action ${chosen===a?'selected':''}`} onClick={()=>{setChosen(a);setOrgs([]);setPickupResult(null);setSelectedOrg(null);}}><span>{ACTION_ICONS[a]}</span><b>{label(a)}</b><small>{eligibleActions[a]?'Available':'Not recommended for this condition'}</small></button>)}</div>
      <p className="phase-subtle">Reuse, Repair, Donate and Recycle are the four official R1 categories. Resale is an optional additional action for suitable items.</p>
      {(activeAction==='REUSE'||activeAction==='REPAIR')&&<div className="phase-info"><h3>{activeAction==='REUSE'?'Reuse ideas':'DIY repair help'}</h3>{activeAction==='REUSE'?(result.reuse_ideas||[]).map((x,i)=><p key={i}>✓ {x}</p>):(result.repair_guides||[]).map((g,i)=><p key={i}><a href={g.url} target="_blank" rel="noopener noreferrer">{g.title} ↗</a></p>)}<p className="phase-subtle">Check item safety and manufacturer recommendations before repairs.</p></div>}
      {activeAction==='REUSE' && <button className="phase-secondary" onClick={saveItem} disabled={!!busy}>Save reused item to my account</button>}
    </section>}
    {result && ['REPAIR','DONATE','RECYCLE'].includes(chosen) && <section className="phase-panel"><div className="phase-title"><span className="phase-step">04</span><div><h2>Nearby {chosen==='REPAIR'?'repair shops':chosen==='DONATE'?'donation organizations':'recycling locations'}</h2><p>Only searches when you request it. OpenStreetMap listings must be confirmed before contacting.</p></div></div>
      <div className="phase-btn-row"><button className="phase-secondary" onClick={enableLocation}>📍 Ask permission to use my location</button><label>Radius <select value={radius} onChange={e=>setRadius(Number(e.target.value))}>{[5000,10000,25000,50000,100000].map(x=><option value={x} key={x}>{x/1000} km</option>)}</select></label></div>
      <div className="phase-grid"><label>Latitude (manual fallback)<input type="number" step="any" placeholder="e.g. 16.989" value={coords?.lat??''} onChange={e=>setCoords(p=>({...p,lat:Number(e.target.value)}))}/></label><label>Longitude<input type="number" step="any" placeholder="e.g. 82.247" value={coords?.lon??''} onChange={e=>setCoords(p=>({...p,lon:Number(e.target.value)}))}/></label></div>
      <button className="phase-button" disabled={!!busy||!coords} onClick={searchOrgs}>{busy==='places'?'Searching OpenStreetMap…':'Search nearby organizations'}</button>
      {coords&&orgs.length>0&&<><p><strong>{orgs.length} sourced OpenStreetMap locations found</strong> within {radius/1000} km. This is a live count, not proof of 30 curated accepting partners.</p>
      <div className="phase-map"><MapContainer key={`${coords.lat}-${coords.lon}-${radius}`} center={[Number(coords.lat),Number(coords.lon)]} zoom={radius>20000?10:12} style={{width:'100%',height:'100%'}} scrollWheelZoom={false}>
        <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
        <Circle center={[Number(coords.lat),Number(coords.lon)]} radius={radius} pathOptions={{color:'#188850',fillOpacity:0.04}}/>
        {orgs.map(o=><Marker key={o.id} position={[o.latitude,o.longitude]}><Popup><strong>{o.name}</strong><br/>{o.type}<br/><a href={o.source_url} target="_blank" rel="noreferrer">View original OSM source</a><br/><button onClick={()=>setSelectedOrg(o)}>Select this place</button></Popup></Marker>)}
      </MapContainer></div><div className="phase-list">{orgs.slice(0,40).map(o=><button key={o.id} className={`phase-list-item ${selectedOrg?.id===o.id?'selected':''}`} onClick={()=>setSelectedOrg(o)}><strong>{o.name}</strong><span>{o.distance_km} km · {o.type} · {o.address}</span><small>{selectedOrg?.id===o.id?'✓ Selected':'Select location'} · <a href={o.source_url} target="_blank" rel="noreferrer" onClick={e=>e.stopPropagation()}>OSM source ↗</a></small></button>)}</div></>}
      <div className="phase-info"><h3>Request pickup (R2)</h3><p className="phase-subtle">Real-world organizations found on the map are not connected to this app. Their requests are saved locally and are <strong>not sent to them</strong>. The fictional test organization can accept in the sandbox.</p>
        {selectedOrg&&<p>Selected: <strong>{selectedOrg.name}</strong></p>}
        <label>Your city or general pickup area (no exact home address) <span className="required">*</span><input value={pickupArea} onChange={e=>setPickupArea(e.target.value)} placeholder="e.g. Kakinada town" /></label>
        <div className="phase-btn-row"><button className="phase-button" disabled={!!busy||!selectedOrg} onClick={()=>createPickup(false)}>Save request for selected OSM location</button><button className="phase-secondary" disabled={!!busy} onClick={()=>createPickup(true)}>Run full pickup demo with test partner</button></div>
        {pickupResult&&<Status kind="success" text={`Pickup #${pickupResult.id}: ${pickupResult.status}. ${pickupResult.note}`}/>}<p className="phase-subtle">For the demo: sign out and log in as partner@revive.test to accept and complete the simulated pickup, then log back in to download its receipt.</p>
      </div>
    </section>}
    {result&&chosen==='RESALE'&&<section className="phase-panel"><div className="phase-title"><span className="phase-step">04</span><div><h2>Smart resale listing</h2><p>Fields adapt to {actualCategory}. Seller can review all AI-proposed details.</p></div></div>
      <div className="phase-grid">{(RESALE_FIELDS[actualCategory]||RESALE_FIELDS.Other).map(f=><label key={f}>{label(f)} (optional)<input value={listing.specs[f]||''} onChange={e=>setListing(p=>({...p,specs:{...p.specs,[f]:e.target.value}}))} placeholder={label(f)} /></label>)}</div>
      <div className="phase-grid"><label>Asking price (₹) – simulated <span className="required">*</span><input type="number" min="0" step="1" value={listing.price} onChange={e=>setListing(p=>({...p,price:e.target.value}))}/></label><label>General area <span className="required">*</span><input value={listing.general_area} onChange={e=>setListing(p=>({...p,general_area:e.target.value}))} placeholder="City / area only" /></label></div>
      <label>Listing description <span className="required">*</span><textarea value={listing.description} onChange={e=>setListing(p=>({...p,description:e.target.value}))} rows="3" placeholder="Describe known faults, accessories and item condition"/></label>
      <button className="phase-button" disabled={!!busy} onClick={publishListing}>{busy==='listing'?'Publishing…':'Publish sandbox resale listing'}</button>{listingResult&&<Status kind="success" text={listingResult}/>}<p className="phase-subtle">Buyers can send an in-app enquiry from Browse Items. No actual purchase or payment is processed.</p>
    </section>}
  </div>;
}
