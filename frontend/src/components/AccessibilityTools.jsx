import React,{useEffect,useRef,useState} from 'react';
import { useLanguage } from '../lib/i18n';
import './AccessibilityTools.css';

const STEPS=[
 ['1. Choose your language','Start by choosing your language. Change it at any time.','🌐'],
 ['2. Add an item','Upload a photo or enter the item name and condition yourself.','📷'],
 ['3. Get a recommendation','Answer the questions, choose your preference and listen to the result.','💡'],
 ['4. Take action','Find nearby organizations, request a demo pickup, save reuse or list a suitable item for resale.','♻️'],
 ['5. Track your impact','Sign in to confirm completed actions, earn points and view the monthly report.','🏆']
];
const GUIDE_KEY='revive-r5-guide-seen';
function firstRun(){try{return !localStorage.getItem(GUIDE_KEY)}catch{return true}}
export default function AccessibilityTools(){
 const {t,language,setLanguage,voiceEnabled,setVoiceEnabled,speak,stop,speechStatus,audioUrl,audioRef,playAudio,onAudioPlay,onAudioError}=useLanguage();
 const [open,setOpen]=useState(firstRun),[step,setStep]=useState(0);
 const dialog=useRef(null), replay=useRef(null);
 function close(){try{localStorage.setItem(GUIDE_KEY,'1')}catch{};setOpen(false);stop();}
 useEffect(()=>{
  const d=dialog.current;
  if(open && d && !d.open){d.showModal();d.querySelector('h2')?.focus();}
  if(!open&&d?.open)d.close();
 },[open]);
 useEffect(()=>{if(audioUrl)playAudio();},[audioUrl,open,playAudio]);
 function replayGuide(){setStep(0);setOpen(true)}
 return <>
 <a className="r5-skip" href="#main-content">{t('Skip to content')}</a>
 <div className="r5-tools" aria-label={t('Language')}>
  <label className="r5-language"><span>🌐 {t('Language')}</span><select aria-label={t('Language')} value={language} onChange={e=>setLanguage(e.target.value)}><option value="en" lang="en">English</option><option value="te" lang="te">తెలుగు</option><option value="hi" lang="hi">हिन्दी</option></select></label>
  <button type="button" aria-pressed={voiceEnabled} onClick={()=>setVoiceEnabled(v=>!v)}>{voiceEnabled?'🔊':'🔇'} {t(voiceEnabled?'Voice on':'Voice off')}</button>
  {language==='te'&&<button type="button" className="r5-test-telugu" onClick={()=>speak("నమస్కారం. ఈ యాప్ మీకు తెలుగులో సహాయం చేస్తుంది.",{force:true,teluguKey:"test"})}>🔊 {t("Test Telugu audio")}</button>}
  <button type="button" onClick={stop}>{t('Stop audio')}</button>
  <button ref={replay} type="button" onClick={replayGuide}>{t('Replay guide')}</button>
 </div>
 {!open&&speechStatus&&<p role="status" className="r5-speech-status">{t(speechStatus)}</p>}
 {!open&&audioUrl&&<div className="r5-audio-player"><label>{t("Telugu audio")}</label><audio ref={audioRef} controls src={audioUrl} aria-label={t("Telugu audio")} onPlay={onAudioPlay} onError={onAudioError}/></div>}
 <dialog ref={dialog} className="r5-dialog" aria-labelledby="r5-guide-title" onCancel={e=>{e.preventDefault();close();}} onClose={()=>{if(open)close();replay.current?.focus()}}>
  <header><span className="r5-guide-brand">ReVive AI</span><button aria-label={t('Close guide')} type="button" onClick={close}>✕</button></header>
  <p className="r5-step">{t('Step')} {step+1} {t('of')} 5</p>
  <progress max={5} value={step+1} aria-label={t('Step')}/>
  <span className="r5-guide-icon" aria-hidden="true">{STEPS[step][2]}</span>
  <h2 id="r5-guide-title" tabIndex={-1}>{t(STEPS[step][0])}</h2>
  <p>{t(STEPS[step][1])}</p>
  {step===0&&<label className="r5-language">{t('Language')} <select value={language} onChange={e=>setLanguage(e.target.value)}><option value="en" lang="en">English</option><option value="te" lang="te">తెలుగు</option><option value="hi" lang="hi">हिन्दी</option></select></label>}
  {open&&speechStatus&&<p role="status" className="r5-speech-status">{t(speechStatus)}</p>}
  {open&&audioUrl&&<div className="r5-audio-player"><label>{t("Telugu audio")}</label><audio ref={audioRef} controls src={audioUrl} aria-label={t("Telugu audio")} onPlay={onAudioPlay} onError={onAudioError}/></div>}
  <button type="button" onClick={()=>speak(t(STEPS[step][0])+'. '+t(STEPS[step][1]),{force:true,teluguKey:'guide-'+(step+1)})}>🔊 {t('Listen')}</button>
  <footer><button type="button" onClick={close}>{t('Skip')}</button>{step>0&&<button type="button" onClick={()=>setStep(s=>s-1)}>{t('Back')}</button>}<button className="r5-primary" type="button" onClick={()=>step===4?close():setStep(s=>s+1)}>{t(step===4?'Finish':'Next')}</button></footer>
 </dialog>
 </>;
}
