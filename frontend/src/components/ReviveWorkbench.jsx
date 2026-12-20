import { useLanguage, useSpeakAlert } from "../lib/i18n";import React, { useEffect, useMemo, useState, useRef } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import markerIcon from 'leaflet/dist/images/marker-icon.png';
import markerShadow from 'leaflet/dist/images/marker-shadow.png';
import 'leaflet/dist/leaflet.css';
import { api, getSession, assetUrl } from '../lib/api';
import './Phase2.css';
import {recommendationVoiceKey,alertVoiceKey} from '../lib/teluguVoice';
L.Icon.Default.mergeOptions({ iconUrl: markerIcon, shadowUrl: markerShadow, iconRetinaUrl: markerIcon });


// Original R1-R4 nearby map design: blue YOU marker, numbered nearby businesses.
const userPositionPin = L.divIcon({className:'revive-you-wrapper',html:'<span class="revive-user-pin">YOU</span>',iconSize:[42,42],iconAnchor:[21,21]});
const directionsUrl = o => `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(`${o.latitude},${o.longitude}`)}`;
function numberedPin(number, selected=false) {
  return L.divIcon({className:'revive-pin-wrapper',
    html:`<span class="revive-numbered-pin${selected?' active':''}">${number}</span>`,
    iconSize:[34,42],iconAnchor:[17,39],popupAnchor:[0,-35]});
}
function MoveMapToSelection({selected}) {
  const map=useMap();
  useEffect(()=>{if(selected)map.flyTo([Number(selected.latitude),Number(selected.longitude)],Math.max(map.getZoom(),14),{duration:0.5});},[map,selected]);
  return null;
}

const CATEGORIES = ['Electronics', 'Furniture', 'Clothing', 'Books', 'Plastic', 'Glass', 'Metal', 'Paper', 'Home Essentials', 'Other'];
const ALL_ACTIONS = ['REUSE', 'REPAIR', 'DONATE', 'RECYCLE', 'RESALE'];
const QUESTIONS = {
  Electronics: [{ key: 'working', label: 'Does it switch on and work safely?', options: ['yes', 'no', 'unknown'] }, { key: 'fault', label: 'What is the main issue?', options: ['none', 'battery', 'screen', 'power', 'other', 'unknown'] }],
  Furniture: [{ key: 'stable', label: 'Is the furniture structurally stable?', options: ['yes', 'no', 'unknown'] }, { key: 'damage', label: 'What kind of damage?', options: ['none', 'scratches', 'loose joints', 'broken part', 'other'] }],
  Clothing: [{ key: 'wearable', label: 'Is it clean and wearable?', options: ['yes', 'no', 'unknown'] }],
  Books: [{ key: 'readable', label: 'Are pages readable and mostly complete?', options: ['yes', 'no', 'unknown'] }],
  'Home Essentials': [{ key: 'safe', label: 'Is the item safe and functional to use?', options: ['yes', 'no', 'unknown'] }]
};
const CONDITIONS = ['excellent', 'good', 'fair', 'poor', 'unknown'];
const RESALE_FIELDS = { Electronics: ['brand', 'model', 'age_years', 'storage_or_capacity', 'battery_health', 'accessories'], Furniture: ['material', 'dimensions', 'age_years', 'damage_details'], Clothing: ['brand', 'size', 'fabric', 'wear_details'], Books: ['title', 'author', 'edition', 'language'], Plastic: ['material_type', 'dimensions'], Glass: ['type', 'dimensions'], Metal: ['metal_type', 'weight_kg'], Paper: ['type', 'quantity'], 'Home Essentials': ['brand', 'material', 'dimensions', 'age_years'], Other: ['brand', 'size', 'details'] };
const ACTION_ICONS = { REUSE: '🔄', REPAIR: '🔧', DONATE: '🎁', RECYCLE: '♻️', RESALE: '🏷️' };
const label = (k) => k.replaceAll('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase());
function Status({ text, kind = 'info' }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();return text ? <div className={`phase-status ${kind}`} role={kind==="error"?"alert":"status"}>{kind==="error"?errorText(text):t(text)} <button type="button" className="r5-listen" onClick={()=>speak(kind==="error"?errorText(text):t(text),{force:true,teluguKey:alertVoiceKey(text,kind)})}>🔊 {t("Read alert aloud")}</button></div> : null;}

export default function ReviveWorkbench({ onNavigate }) {const { t, language, speak, voiceEnabled, errorText } = useLanguage();
  const [category, setCategory] = useState('Electronics');
  const [mode, setMode] = useState('single');
  const [photo, setPhoto] = useState(null);
  const [preview, setPreview] = useState('');
  const [objects, setObjects] = useState([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [manualName, setManualName] = useState('');
  const [condition, setCondition] = useState('unknown');
  const [answers, setAnswers] = useState({});
  const [preferred, setPreferred] = useState('');
  const [notes, setNotes] = useState('');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  useSpeakAlert(error);
  const [analysisNote, setAnalysisNote] = useState('');
  const [result, setResult] = useState(null);
  const [chosen, setChosen] = useState('');
  const [coords, setCoords] = useState(null);
  const [radius, setRadius] = useState(10000);
  const [orgs, setOrgs] = useState([]);
  const latestNearbyRequest = useRef(0);
  const [placesMeta,setPlacesMeta] = useState(null);
  const [strongOnly,setStrongOnly] = useState(false);
  const [selectedOrg, setSelectedOrg] = useState(null);
  const [pickupArea, setPickupArea] = useState('');
  const [pickupResult, setPickupResult] = useState(null);
  const [listing, setListing] = useState({ price: '', description: '', general_area: '', specs: {} });
  const [listingResult, setListingResult] = useState('');
  const shownOrgs = strongOnly ? orgs.filter(o=>o.match_strength==='strong') : orgs;
  const active = objects[selectedIndex];
  const actualCategory = active?.category || category;
  const itemName = manualName || active?.item_name || '';
  const relevantQuestions = QUESTIONS[actualCategory] || [];
  const signedIn = !!getSession()?.access_token;
  const placeType = chosen === 'REPAIR' ? 'repair' : chosen === 'DONATE' ? 'donate' : actualCategory === 'Electronics' ? 'e_waste' : 'recycle';
  const eligibleActions = result?.eligibility || {};
  const activeAction = chosen || result?.recommended_action;
  const photoDisplay = photo ? photo.name : '';
  useEffect(() => () => {if (preview) URL.revokeObjectURL(preview);}, [preview]);
  function choosePhoto(file) {setPhoto(file || null);setPreview((old) => {if (old) URL.revokeObjectURL(old);return file ? URL.createObjectURL(file) : '';});setObjects([]);setResult(null);setError('');setAnalysisNote('');setSelectedIndex(0);setManualName('');setCondition('unknown');}
  function pickItem(i) {setSelectedIndex(i);setManualName('');setCondition(objects[i]?.condition || 'unknown');setAnswers({});setResult(null);setChosen('');setOrgs([]);setPlacesMeta(null);setSelectedOrg(null);setPickupResult(null);setListingResult('');}
  async function analyze() {if (!photo) {setError('Please select a photo first.');return;}setBusy('analyzing');setError('');setResult(null);try {
      const fd = new FormData();fd.append('file', photo);fd.append('category', category);fd.append('mode', mode);fd.append('language',language);
      const data = await api('/api/ai/analyze', { method: 'POST', body: fd });
      setObjects(data.objects || []);setSelectedIndex(0);setCondition(data.objects?.[0]?.condition || 'unknown');setAnalysisNote('Real Gemini photo analysis completed. Confirm the estimated item condition and answers before deciding.');
      if (!data.objects?.length) setError('No distinguishable item was found. You can enter an item name manually.');
    } catch (e) {setError(e.message);setAnalysisNote('Manual mode available below; it uses your own item details, not automatic photo recognition.');} finally {setBusy('');}}
  async function recommend() {setError('');setResult(null);if (!itemName.trim() || itemName.trim().length < 2) {setError('Enter the recognized or manual item name.');return;}
    if (['Electronics', 'Furniture', 'Clothing', 'Books', 'Home Essentials'].includes(actualCategory) && condition === 'unknown') {setError('Select the item condition for this category.');return;}
    const missing = relevantQuestions.find((q) => !answers[q.key]);if (missing) {setError(`Answer mandatory question: ${missing.label}`);return;}
    setBusy('recommending');try {const data = await api('/api/decisions/recommend', { method: 'POST', body: { item_name: itemName, category: actualCategory, condition, answers, desired_action: preferred || null, optional_notes: notes } });
      setResult(data);speak(t("Recommendation")+": "+t(data.recommended_action)+". "+t(data.reason),{teluguKey:recommendationVoiceKey(data)});setChosen(data.recommended_action);setSelectedOrg(null);setOrgs([]);setPlacesMeta(null);setPickupResult(null);setListingResult('');}
    catch (e) {setError(e.message);} finally {setBusy('');}}
  function enableLocation() {setError('');if (!navigator.geolocation) {setError('Geolocation is not supported; enter latitude/longitude manually below.');return;}
    if (!window.confirm(t('Allow ReVive AI to request your approximate location? You can decline and enter coordinates manually.'))) return;
    navigator.geolocation.getCurrentPosition((pos) => {const next={lat:+pos.coords.latitude.toFixed(6),lon:+pos.coords.longitude.toFixed(6)};setCoords(next);searchOrgs(next);}, () => setError('Location permission denied. Enter coordinates manually below.'), { timeout:12000,enableHighAccuracy:false });}
  async function searchOrgs(targetCoords=coords) {
    const lat=Number(targetCoords?.lat), lon=Number(targetCoords?.lon);
    if (!targetCoords || !Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat)>90 || Math.abs(lon)>180 || (lat===0 && lon===0)) {
      setError('Enable location or enter valid latitude and longitude.');
      return;
    }
    // A failed provider request should never erase previously discovered real venues.
    // Cache only public venue records (not the user's exact location) in their own browser.
    const cacheKey=`revive:places:v2:${placeType}:${actualCategory.toLowerCase()}:${radius}:${lat.toFixed(2)}:${lon.toFixed(2)}`;
    const run=++latestNearbyRequest.current;
    let saved=null;
    try {
      const candidate=JSON.parse(localStorage.getItem(cacheKey)||'null');
      if(candidate && Array.isArray(candidate.places) && candidate.places.length && Date.now()-candidate.savedAt<24*3600*1000) saved=candidate.places;
    }catch(_ignored){};
    setBusy('places');setError('');setSelectedOrg(null);
    if(saved){
      setOrgs(saved);
      setPlacesMeta({providers:['Previously found places (cached)'],warning:'Using previously returned map records while refreshing. Call businesses to reconfirm details.',note:'Cached provider records; not verified partners.'});
    }
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),75000);
    try {
      const p=new URLSearchParams({lat:String(lat),lon:String(lon),radius:String(radius),type:placeType,category:actualCategory});
      const data=await api('/api/organizations/nearby?'+p,{signal:controller.signal});
      if(run!==latestNearbyRequest.current)return;
      const found=Array.isArray(data.organizations)?data.organizations.filter(o=>Number.isFinite(+o.latitude)&&Number.isFinite(+o.longitude)&&o.source_url):[];
      if(found.length){
        setOrgs(found);
        setPlacesMeta({providers:data.providers||[],warning:data.search_warning||'',note:data.coverage_note||'',geoapifyConfigured:!!data.geoapify_configured});
        try {localStorage.setItem(cacheKey,JSON.stringify({savedAt:Date.now(),places:found}));}catch(_ignored){}
      }else if(saved?.length){
        setPlacesMeta({providers:['Previously found places (cached)'],warning:'Live lookup returned no places. Showing earlier source-backed locations instead. Recheck business details before visiting.',note:'Cached provider records; not verified partners.'});
      }else {
        setOrgs([]);
        setPlacesMeta({providers:data.providers||[],warning:data.search_warning||'',note:data.coverage_note||'',geoapifyConfigured:!!data.geoapify_configured});
        setError(data.search_warning || 'The location provider returned no matching mapped businesses. Check Geoapify configuration or the external map directory.');
      }
    }catch(e){
      if(run!==latestNearbyRequest.current)return;
      if(saved?.length){
        setPlacesMeta({providers:['Previously found places (cached)'],warning:'Live search failed. Showing previously returned locations; verify before contacting.',note:'Cached provider records; not verified partners.'});
      }else {
        setError(controller.signal.aborted?'Location search timed out. Try a smaller radius and check that Geoapify is configured.':e.message);
      }
    }finally{clearTimeout(timer);if(run===latestNearbyRequest.current)setBusy('');}
  }
  async function createPickup(demo = false) {if (!signedIn) {setError('Please log in as a user to request a pickup.');return;}
    if (!pickupArea.trim()) {setError('Enter an approximate pickup city/area (not your full home address).');return;}
    if (!demo && !selectedOrg) {setError('Select an organization on the map, or choose the simulated partner demo.');return;}
    setBusy('pickup');setError('');try {const data = await api('/api/pickups', { method: 'POST', body: { item_name: itemName, category: actualCategory, action: chosen, organization_name: demo ? 'Demo Partner (simulated)' : selectedOrg.name, organization_source: demo ? null : selectedOrg.source_url, area: pickupArea, demo_partner: demo } });
      setPickupResult(data);} catch (e) {setError(e.message);} finally {setBusy('');}}
  async function uploadPhotoForListing() {if (!photo) return null;const fd = new FormData();fd.append('file', photo);return (await api('/api/media/upload', { method: 'POST', body: fd })).url;}
  async function publishListing() {if (!signedIn) {setError('Sign in before publishing a resale listing.');return;}
    if (!result?.resale_suitable) {setError('This item is not considered suitable for resale.');return;}
    if (!listing.description.trim() || !listing.general_area.trim() || listing.price === '' || Number(listing.price) < 0) {setError('Enter price, description and general location.');return;}
    setBusy('listing');setError('');try {const photoUrl = await uploadPhotoForListing();const data = await api('/api/marketplace/listings', { method: 'POST', body: { title: itemName, category: actualCategory, condition, price: Number(listing.price), description: listing.description, general_area: listing.general_area, specs: listing.specs, image_url: photoUrl } });setListingResult(`Resale listing #${data.id} saved. No actual payment is processed.`);}
    catch (e) {setError(e.message);} finally {setBusy('');}}
  async function saveItem() {if (!signedIn) {setError('Sign in to save this item to your account.');return;}
    setBusy('saving');setError('');try {let image_url = null;if (photo) image_url = await uploadPhotoForListing();const data = await api('/api/items', { method: 'POST', body: { name: itemName, category: actualCategory, condition, mode, selected_action: chosen, reason: result.reason, answers, image_url } });setAnalysisNote(`Item #${data.id} saved to your account.${chosen === 'REUSE' ? ' Open My Impact to confirm reuse and earn points.' : ''}`);} catch (e) {setError(e.message);} finally {setBusy('');}}
  return <div className="phase-page">
    <div className="phase-head"><div><span className="phase-eyebrow">{t("REUSE · REPAIR · DONATE · RECYCLE · RESALE")}</span><h1>{t("Smart Item Journey")}</h1><p>{t("Upload once. Get an explainable recommendation and complete the next step.")}</p></div><span className="phase-pill">{t("R1 + R2 • Phase 2")}</span></div>
    <section className="phase-panel"><div className="phase-title"><span className="phase-step">01</span><div><h2>{t("Describe your image")}</h2><p>{t("Choose a category and photo type before uploading.")}</p></div></div>
      <div className="phase-grid"><label>{t("Item category") + " "}<span className="required">*</span><select value={category} onChange={(e) => {setCategory(e.target.value);setAnswers({});setResult(null);setObjects([]);setCondition('unknown');}}>{t(CATEGORIES.map((x) => <option key={x} value={x}>{t(x)}</option>))}</select></label>
      <label>{t("What does the photo show?") + " "}<span className="required">*</span><select value={mode} onChange={(e) => {setMode(e.target.value);setObjects([]);setResult(null);}}><option value="single">{t("One item (single)")}</option><option value="group">{t("Multiple items (group photo)")}</option></select></label></div>
      <label className="phase-upload">📸 <strong>{t(photoDisplay || 'Choose a photo (JPG, PNG, WebP; max 5MB)')}</strong><input className="r5-file-input" aria-label={t("Choose a photo")} type="file" accept="image/png,image/jpeg,image/webp" onChange={(e) => choosePhoto(e.target.files?.[0])} /></label>
      {t(preview && <img className="phase-preview" src={preview} alt={t("Selected household item")} />)}
      <div className="phase-btn-row"><button className="phase-button" disabled={busy === 'analyzing' || !photo} onClick={analyze}>{t(busy === 'analyzing' ? 'Analyzing photo…' : '✨ Identify item with AI')}</button><span className="phase-subtle">{t("Gemini API key + internet required for actual image identification.")}</span></div>
      {t(objects.length > 0 && <><h3>{t("Items identified") + " "}{t(mode === 'group' ? `(${objects.length} types detected)` : '')}</h3><div className="phase-object-grid">{t(objects.map((o, i) => <button key={i} aria-pressed={selectedIndex===i} className={`phase-object ${selectedIndex === i ? 'selected' : ''}`} onClick={() => pickItem(i)}><strong>{t(o.item_name)}</strong><span>{t(o.category)} · {t(o.condition)}{" " + t("· approx.") + " "}{t(o.estimated_count)}{" " + t("item(s)")}</span><small>{t("Model confidence estimate:") + " "}{t(Math.round(o.confidence * 100))}%</small></button>))}</div><p className="phase-subtle">{t("For group photos, select each detected item and repeat its questionnaire. Check that no items were missed.")}</p></>)}
    </section>
    <section className="phase-panel"><div className="phase-title"><span className="phase-step">02</span><div><h2>{t("Answer the essential questions")}</h2><p>{t("Questions update automatically by item category. No unnecessary mandatory questions for plastic, glass, paper or metal.")}</p></div></div>
      <div className="phase-grid"><label>{t("Item name (editable)") + " "}<span className="required">*</span><input placeholder={t("e.g. Used laptop, wooden chair, plastic bottle")} value={manualName || active?.item_name || ''} onChange={(e) => setManualName(e.target.value)} /></label>
        <label>{t("Category being evaluated")}<input value={t(actualCategory)} readOnly /></label></div>
      <div className="phase-grid">{t(['Electronics', 'Furniture', 'Clothing', 'Books', 'Home Essentials'].includes(actualCategory) ? <label>{t("Item condition") + " "}<span className="required">*</span><select value={condition} onChange={(e) => setCondition(e.target.value)}>{t(CONDITIONS.map((x) => <option key={x} value={x}>{t(label(x))}</option>))}</select></label> : <label>{t("Item condition (optional; AI estimate if available)")}<select value={condition} onChange={(e) => setCondition(e.target.value)}>{t(CONDITIONS.map((x) => <option key={x} value={x}>{t(label(x))}</option>))}</select></label>)}
      {t(relevantQuestions.map((q) => <label key={q.key}>{t(q.label)} <span className="required">*</span><select value={answers[q.key] || ''} onChange={(e) => setAnswers((a) => ({ ...a, [q.key]: e.target.value }))}><option value="">{t("Choose an answer")}</option>{t(q.options.map((o) => <option key={o} value={o}>{t(label(o))}</option>))}</select></label>))}</div>
      {t(!relevantQuestions.length && <p className="phase-subtle">{t("No extra mandatory questions are needed for this category. Check the photo and any safety concerns.")}</p>)}
      <div className="phase-grid"><label>{t("Preferred action (optional)")}<select value={preferred} onChange={(e) => setPreferred(e.target.value)}><option value="">{t("Let ReVive recommend the best option")}</option>{t(ALL_ACTIONS.map((a) => <option key={a} value={a}>{t(label(a))}</option>))}</select></label><label>{t("Do you have a specific idea or request? (optional)")}<textarea rows="2" value={notes} maxLength={500} placeholder={t("e.g. I'd prefer to sell if safe, or suggest a creative reuse idea")} onChange={(e) => setNotes(e.target.value)} /></label></div>
      <button className="phase-button" disabled={!!busy} onClick={recommend}>{t(busy === 'recommending' ? 'Evaluating…' : '🌿 Get my best options')}</button>
    </section>
    {t(error && <Status text={error} kind="error" />)}{t(analysisNote && <Status text={analysisNote} />)}
    {t(result && <section className="phase-panel"><div className="phase-title"><span className="phase-step">03</span><div><h2>{t("AI-assisted decision")}</h2><p>{t("Explainable rules combine your item condition, safety answers and preferences.")}</p></div></div>
      <div className="phase-highlight"><span>{t(ACTION_ICONS[result.recommended_action])}{" " + t("Suggested best path")}</span><h2>{t(label(result.recommended_action))}</h2><p>{t(result.reason)}</p><button type="button" className="r5-listen" onClick={()=>speak(t("Recommendation")+": "+t(result.recommended_action)+". "+t(result.reason),{force:true,teluguKey:recommendationVoiceKey(result)})}>🔊 {t("Read result aloud")}</button></div>
      <h3>{t("Choose what you want to do")}</h3><div className="phase-action-grid">{t(ALL_ACTIONS.map((a) => <button key={a} disabled={!eligibleActions[a]} aria-pressed={chosen===a} className={`phase-action ${chosen === a ? 'selected' : ''}`} onClick={() => {setChosen(a);setOrgs([]);setPlacesMeta(null);setPickupResult(null);setSelectedOrg(null);}}><span>{t(ACTION_ICONS[a])}</span><b>{t(label(a))}</b><small>{t(eligibleActions[a] ? 'Available' : 'Not recommended for this condition')}</small></button>))}</div>
      <p className="phase-subtle">{t("Reuse, Repair, Donate and Recycle are the four official R1 categories. Resale is an optional additional action for suitable items.")}</p>
      {t((activeAction === 'REUSE' || activeAction === 'REPAIR') && <div className="phase-info"><h3>{t(activeAction === 'REUSE' ? 'Reuse ideas' : 'DIY repair help')}</h3>{t(activeAction === 'REUSE' ? (result.reuse_ideas || []).map((x, i) => <p key={i}>✓ {t(x)}</p>) : (result.repair_guides || []).map((g, i) => <p key={i}><a href={g.url} target="_blank" rel="noopener noreferrer">{t(g.title)} ↗</a></p>))}<p className="phase-subtle">{t("Check item safety and manufacturer recommendations before repairs.")}</p></div>)}
      {t(activeAction === 'REUSE' && <button className="phase-secondary" onClick={saveItem} disabled={!!busy}>{t("Save reused item to my account")}</button>)}
    </section>)}
    {t(result && ['REPAIR', 'DONATE', 'RECYCLE'].includes(chosen) && <section className="phase-panel"><div className="phase-title"><span className="phase-step">04</span><div><h2>{t("Nearby") + " "}{t(chosen === 'REPAIR' ? 'repair shops' : chosen === 'DONATE' ? 'donation organizations' : 'recycling locations')}</h2><p>{t("Allow location to display the map and automatically search nearby places. Verify listings before contacting.")}</p></div></div>
      <div className="phase-btn-row"><button className="phase-secondary" onClick={enableLocation}>{t("📍 Ask permission to use my location")}</button><label>{t("Radius") + " "}<select value={radius} onChange={(e) => setRadius(Number(e.target.value))}>{t([5000, 10000, 25000, 50000, 100000].map((x) => <option value={x} key={x}>{t(x / 1000)}{" " + t("km")}</option>))}</select></label></div>
      <div className="phase-grid"><label>{t("Latitude (manual fallback)")}<input type="number" step="any" placeholder={t("e.g. 16.989")} value={coords?.lat ?? ''} onChange={(e) => setCoords((p) => ({ ...p, lat: Number(e.target.value) }))} /></label><label>{t("Longitude")}<input type="number" step="any" placeholder={t("e.g. 82.247")} value={coords?.lon ?? ''} onChange={(e) => setCoords((p) => ({ ...p, lon: Number(e.target.value) }))} /></label></div>
      <button className="phase-button" disabled={!!busy || !coords} onClick={searchOrgs}>{t(busy === 'places' ? 'Searching nearby places…' : 'Search nearby organizations')}</button>
      {coords && <>
        <div className="revive-map-intro" role="status">
          <strong>{busy==='places'?t('Finding real nearby places…'):`${shownOrgs.length} ${t('places shown')}`}</strong>
          <span>{t(actualCategory)} · {t(chosen.toLowerCase())} · {t('Within')} {radius/1000} {t('km')}</span>
          {placesMeta?.providers?.length>0 && <span>{t('Source')}: {placesMeta.providers.join(' + ')}</span>}
        </div>
        <div className="phase-map revive-results-map"><MapContainer key={`${coords.lat}-${coords.lon}-${radius}`} center={[Number(coords.lat),Number(coords.lon)]} zoom={radius>20000?10:12} style={{width:'100%',height:'100%'}} scrollWheelZoom={false}>
          <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          <Marker icon={userPositionPin} position={[Number(coords.lat),Number(coords.lon)]}><Popup>{t('Your selected search location')}</Popup></Marker>
          <MoveMapToSelection selected={selectedOrg}/>
          {shownOrgs.map((o,i)=><Marker key={o.id} icon={numberedPin(i+1,selectedOrg?.id===o.id)} position={[o.latitude,o.longitude]}>
            <Popup><div className="revive-popup"><strong>{i+1}. {o.name}</strong><p>{o.address}</p><p>{o.distance_km} {t('km away')} · {t(o.match_reason||o.type)}</p>
            {o.phone && <p><a href={`tel:${o.phone}`}>{t('Call')} {o.phone}</a></p>}
            <p><a href={directionsUrl(o)} target="_blank" rel="noopener noreferrer">{t('Directions')}</a> · <a href={o.source_url} target="_blank" rel="noopener noreferrer">{t('Source listing')}</a></p>
            <button type="button" onClick={()=>setSelectedOrg(o)}>{t('Select this place')}</button></div></Popup>
          </Marker>)}
        </MapContainer></div>
        <div className="revive-results-toolbar">
          <div><h3>{t(chosen==='REPAIR'?'Nearby repair services':chosen==='DONATE'?'Nearby donation/reuse candidates':'Nearby recycling locations')}</h3><p>{t('Tap a numbered pin or a place below to see its details.')}</p></div>
          <label className="revive-strong-filter"><input type="checkbox" checked={strongOnly} onChange={e=>setStrongOnly(e.target.checked)}/>{t('Strong category matches only')}</label>
        </div>
        {placesMeta?.warning && <div className="revive-source-warning">{t('Location lookup status')}: {placesMeta.warning}</div>}
        {!busy && !shownOrgs.length && <div className="revive-no-results"><strong>{t('No matching shop pins available in the current data sources.')}</strong><p>{t('This does not mean nearby businesses do not exist. Add real sourced businesses or configure GEOAPIFY_API_KEY for live location searches.')}</p></div>}
        <div className="revive-place-list">{shownOrgs.slice(0,50).map((o,i)=><article key={o.id} className={`revive-place-card ${selectedOrg?.id===o.id?'selected':''}`}>
          <button type="button" className="revive-place-main" onClick={()=>setSelectedOrg(o)}><span className="revive-place-index">{i+1}</span><span className="revive-place-copy"><strong>{o.name}</strong><small>{o.distance_km} {t('km away')} · {o.address}</small><small>{t(o.match_reason||o.type)}</small></span></button>
          <div className="revive-place-links"><span>{o.match_strength==='strong'?t('Category match'):t('Possible match')}</span><a href={directionsUrl(o)} target="_blank" rel="noopener noreferrer">{t('Directions')}</a>{o.phone&&<a href={`tel:${o.phone}`}>{t('Call')}</a>}{o.website&&<a href={o.website} target="_blank" rel="noopener noreferrer">{t('Website')}</a>}{o.source_url&&<a href={o.source_url} target="_blank" rel="noopener noreferrer">{t('Source listing')}</a>}</div>
        </article>)}</div>
        <p className="phase-subtle">{t('A place on the map does not guarantee that it accepts or repairs your specific item. Confirm before visiting.')}</p>
        <p><a className="revive-maps-fallback" target="_blank" rel="noopener noreferrer" href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${actualCategory} ${chosen==='REPAIR'?'repair shop':chosen==='DONATE'?'donation NGO charity':'recycling centre'} near ${coords.lat},${coords.lon}`)}`}>{t('Search related places directly in Google Maps')} ↗</a></p>
      </>}
      <div className="phase-info"><h3>{t("Request pickup (R2)")}</h3><p className="phase-subtle">{t("Real-world organizations found on the map are not connected to this app. Their requests are saved locally and are") + " "}<strong>{t("not sent to them")}</strong>{t(". The fictional test organization can accept in the sandbox.")}</p>
        {t(selectedOrg && <p>{t("Selected:") + " "}<strong>{t(selectedOrg.name)}</strong> · <a href={selectedOrg.source_url} target="_blank" rel="noreferrer">{t("Source ↗")}</a></p>)}
        <label>{t("Your city or general pickup area (no exact home address)") + " "}<span className="required">*</span><input value={pickupArea} onChange={(e) => setPickupArea(e.target.value)} placeholder={t("e.g. Kakinada town")} /></label>
        <div className="phase-btn-row"><button className="phase-button" disabled={!!busy || !selectedOrg} onClick={() => createPickup(false)}>{t("Save request for selected location")}</button><button className="phase-secondary" disabled={!!busy} onClick={() => createPickup(true)}>{t("Run full pickup demo with test partner")}</button></div>
        {t(pickupResult && <Status kind="success" text={`Pickup #${pickupResult.id}: ${pickupResult.status}. ${pickupResult.note}`} />)}<p className="phase-subtle">{t("For the demo: sign out and log in as partner@example.com to accept and complete the simulated pickup, then log back in to download its receipt.")}</p>
      </div>
    </section>)}
    {t(result && chosen === 'RESALE' && <section className="phase-panel"><div className="phase-title"><span className="phase-step">04</span><div><h2>{t("Smart resale listing")}</h2><p>{t("Fields adapt to") + " "}{t(actualCategory)}{t(". Seller can review all AI-proposed details.")}</p></div></div>
      <div className="phase-grid">{t((RESALE_FIELDS[actualCategory] || RESALE_FIELDS.Other).map((f) => <label key={f}>{t(label(f))}{" " + t("(optional)")}<input value={listing.specs[f] || ''} onChange={(e) => setListing((p) => ({ ...p, specs: { ...p.specs, [f]: e.target.value } }))} placeholder={t(label(f))} /></label>))}</div>
      <div className="phase-grid"><label>{t("Asking price (₹) – simulated") + " "}<span className="required">*</span><input type="number" min="0" step="1" value={listing.price} onChange={(e) => setListing((p) => ({ ...p, price: e.target.value }))} /></label><label>{t("General area") + " "}<span className="required">*</span><input value={listing.general_area} onChange={(e) => setListing((p) => ({ ...p, general_area: e.target.value }))} placeholder={t("City / area only")} /></label></div>
      <label>{t("Listing description") + " "}<span className="required">*</span><textarea value={listing.description} onChange={(e) => setListing((p) => ({ ...p, description: e.target.value }))} rows="3" placeholder={t("Describe known faults, accessories and item condition")} /></label>
      <button className="phase-button" disabled={!!busy} onClick={publishListing}>{t(busy === 'listing' ? 'Publishing…' : 'Publish sandbox resale listing')}</button>{t(listingResult && <Status kind="success" text={listingResult} />)}<p className="phase-subtle">{t("Buyers can send an in-app enquiry from Browse Items. No actual purchase or payment is processed.")}</p>
    </section>)}
  </div>;
}
