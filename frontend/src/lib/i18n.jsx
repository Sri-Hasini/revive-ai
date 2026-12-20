import React, {createContext, useCallback, useContext, useEffect, useMemo, useRef, useState} from 'react';
import catalog from './translations.json';
import {teluguClip, alertVoiceKey} from './teluguVoice';

export const LOCALES = {en:'en-IN', te:'te-IN', hi:'hi-IN'};
const LANG_KEY = 'revive-language';
const VOICE_KEY = 'revive-voice';
const safeGet = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const safeSet = (key, value) => { try { localStorage.setItem(key, value); } catch {} };
const esc = s => s.replace(/[.*+?^$\x7b\x7d()|[\]\\]/g, '\\$&');
const lower = new Map(Object.entries(catalog).filter(([s])=>!s.includes('{}')).map(([s,v])=>[s.toLowerCase(),v]));
const patterns = Object.entries(catalog).filter(([k])=>k.includes('{}')).map(([key,values])=>({key,values,regex:new RegExp('^'+key.split('{}').map(esc).join('(.*?)')+'$','i')}));
export function translate(value,lang='en'){
 if(typeof value!=='string'||lang==='en'||!LOCALES[lang]||!value.trim())return value;
 const n=lang==='te'?0:1, trimmed=value.trim(), canonical=trimmed.replace(/\s+/g,' ');
 const direct=catalog[canonical]||lower.get(canonical.toLowerCase());
 if(direct)return value.replace(trimmed,direct[n]);
 // Recommendation reasons can contain multiple controlled sentences. Keep item names intact.
 const sentenceStarts=/(?:\. )(?=(?:The |Potentially |You preferred |Your preferred |Your optional note |We considered |Open My Impact ))/g;
 if(sentenceStarts.test(canonical)){sentenceStarts.lastIndex=0;return canonical.split(sentenceStarts).map((v,i,a)=>translate(v+(i<a.length-1?'.':''),lang)).join(' ');}
 for(const {regex,values,key} of patterns){
  const match=canonical.match(regex);if(!match)continue;
  let captures=match.slice(1);
  if(key.startsWith('The {}')||key.startsWith('Clean and safely'))return values[n].replace(/\x7b\x7d/g,()=>captures.shift());
  return values[n].replace(/\x7b\x7d/g,()=>translate(captures.shift()||'',lang));
 }
 // Known variable status messages/results; don't guess a translation for user content.
 if(canonical.startsWith('Vision API error:'))return translate('Something went wrong. Check your details and try again.',lang);
 if(canonical.startsWith('OpenStreetMap lookup currently unavailable:'))return translate('OpenStreetMap lookup currently unavailable.',lang);
 return value;
}
export function translateError(value,lang='en'){
 const original=String(value||'Something went wrong. Check your details and try again.');
 const result=translate(original,lang);
 return lang!=='en'&&result===original?translate('Something went wrong. Check your details and try again.',lang):result;
}
const Context=createContext(null);
export function LanguageProvider({children}){
 const [language,setLang]=useState(()=>{const saved=safeGet(LANG_KEY);return LOCALES[saved]?saved:'en'});
 const [voiceEnabled,setVoiceEnabled]=useState(()=>safeGet(VOICE_KEY)!=='off');
 const [speechStatus,setSpeechStatus]=useState('');
 const [audioUrl,setAudioUrl]=useState('');
 const workerRef=useRef(null), audioRef=useRef(null), urlRef=useRef(''),generation=useRef(0), fallbackRef=useRef(null);
 const t=useCallback(value=>translate(value,language),[language]);
 const errorText=useCallback(value=>translateError(value,language),[language]);
 // One speech request at a time, including the offline Telugu worker. Older
 // requests cannot restart playback after stop or a language change.
 const stop=useCallback(()=>{
   generation.current++;fallbackRef.current=null;
   window.speechSynthesis?.cancel();
   workerRef.current?.terminate();workerRef.current=null;
   if(urlRef.current){if(urlRef.current.startsWith('blob:'))URL.revokeObjectURL(urlRef.current);urlRef.current='';}
   if(audioRef.current){audioRef.current.pause();audioRef.current.removeAttribute('src');audioRef.current.load();}
   setAudioUrl('');setSpeechStatus('');
 },[]);
 useEffect(()=>{document.documentElement.lang=language;safeSet(LANG_KEY,language);},[language]);
 useEffect(()=>{safeSet(VOICE_KEY,voiceEnabled?'on':'off');if(!voiceEnabled)stop();},[voiceEnabled,stop]);
 useEffect(()=>()=>{workerRef.current?.terminate();if(urlRef.current.startsWith('blob:'))URL.revokeObjectURL(urlRef.current);},[]);
 const setLanguage=useCallback(lang=>{if(!LOCALES[lang])return;stop();setLang(lang);},[stop]);
 const speak=useCallback((text,{force=false,teluguKey=null}={})=>{
  if(!force&&!voiceEnabled)return false;
  const clip=language==='te'?teluguClip(teluguKey):null;
  const localized=String(clip?.text||t(text)||'').trim();
  if(!localized)return false;
  stop();
  const request=generation.current;
  if(language==='te'){
   // Primary path: bundled neural audio trained for Telugu (India).
   // Secondary: matching local native voice or the original eSpeak offline worker.
   function offline(){
    if(generation.current!==request)return false;
    fallbackRef.current=null;
    setSpeechStatus('Preparing Telugu audio…');
    try {
     const worker=new Worker(new URL('./teluguSpeech.worker.js',import.meta.url),{type:'module'});
     workerRef.current=worker;
     function fail(){
       if(generation.current!==request)return;
       worker.terminate();workerRef.current=null;
       setSpeechStatus('Telugu audio could not be generated. Please try again.');
     }
     worker.onerror=fail;
     worker.onmessage=({data})=>{
       if(generation.current!==request)return;
       if(!data?.ok){fail();return;}
       worker.terminate();workerRef.current=null;
       const url=URL.createObjectURL(new Blob([data.wav],{type:'audio/wav'}));
       urlRef.current=url;setAudioUrl(url);
       setSpeechStatus('Telugu audio ready. Press play if it does not start.');
     };
     worker.postMessage({text:localized.slice(0,2500)});
     return true;
    } catch {
     setSpeechStatus('Telugu audio could not be generated. Please try again.');
     return false;
    }
   }
   function fallback(){
    if(generation.current!==request)return false;
    fallbackRef.current=null;
    if('speechSynthesis' in window && 'SpeechSynthesisUtterance' in window){
     const synth=window.speechSynthesis;
     // Only local voices: do not send household text to a remote TTS service.
     const voice=synth.getVoices().find(v=>v.localService===true && v.lang.toLowerCase().replace('_','-')==='te-in');
     if(voice){
      try{
       const utterance=new SpeechSynthesisUtterance(localized);utterance.voice=voice;utterance.lang='te-IN';utterance.rate=.90;
       utterance.onerror=e=>{if(!['canceled','interrupted'].includes(e.error))offline();};
       synth.speak(utterance);return true;
      }catch{ return offline(); }
     }
    }
    return offline();
   }
   if(clip){
    // No text leaves the browser; this is a WAV asset included in the project.
    fallbackRef.current=()=>{urlRef.current='';setAudioUrl('');fallback();};
    urlRef.current=clip.url;setAudioUrl(clip.url);
    if(audioRef.current){audioRef.current.src=clip.url;audioRef.current.play().catch(()=>{});}
    setSpeechStatus('Telugu audio ready. Press play if it does not start.');
    return true;
   }
   return fallback();
  }
  if(!('speechSynthesis' in window)||!('SpeechSynthesisUtterance' in window)){setSpeechStatus('Speech is not available in this browser.');return false;}
  const synth=window.speechSynthesis;
  const voices=synth.getVoices();
  const target=LOCALES[language];
  const voice=voices.find(v=>v.lang.toLowerCase()===target.toLowerCase())||voices.find(v=>v.lang.toLowerCase().startsWith(language));
  if(voices.length&&!voice){setSpeechStatus('No matching voice is installed. Add your selected language voice in device settings.');return false;}
  const message=new SpeechSynthesisUtterance(localized);message.lang=target;message.rate=.92;if(voice)message.voice=voice;
  message.onerror=(event)=>{if(generation.current===request&&!['canceled','interrupted'].includes(event.error))setSpeechStatus('No matching voice is installed. Add your selected language voice in device settings.');};
  synth.speak(message);return true;
 },[language,voiceEnabled,t,stop]);
 const playAudio=useCallback(()=>{
    const audio=audioRef.current;
    if(!audio||!urlRef.current)return;
    const request=generation.current;
    audio.play().catch(()=>{
      if(generation.current===request)setSpeechStatus('Telugu audio ready. Press play if it does not start.');
    });
 },[]);
 const onAudioPlay=useCallback(()=>setSpeechStatus(''),[]);
 const onAudioError=useCallback(()=>{if(fallbackRef.current){const retry=fallbackRef.current;fallbackRef.current=null;retry();}else if(urlRef.current)setSpeechStatus('Telugu audio could not be played. Please try again.');},[]);
 const value=useMemo(()=>({language,setLanguage,t,errorText,speak,stop,voiceEnabled,setVoiceEnabled,speechStatus,audioUrl,audioRef,playAudio,onAudioPlay,onAudioError}),[language,setLanguage,t,errorText,speak,stop,voiceEnabled,speechStatus,audioUrl,playAudio,onAudioPlay,onAudioError]);
 return <Context.Provider value={value}>{children}</Context.Provider>;
}
export function useLanguage(){return useContext(Context);}
export function useSpeakAlert(message){
 const {speak,errorText,voiceEnabled}=useLanguage();
 useEffect(()=>{if(message&&voiceEnabled)speak(errorText(message),{teluguKey:alertVoiceKey(message)});},[message,speak,errorText,voiceEnabled]);
}
