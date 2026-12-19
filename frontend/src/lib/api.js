const API = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
export const apiBase = API;
export function getSession() {
  try { return JSON.parse(localStorage.getItem('revive-session') || 'null'); }
  catch { return null; }
}
export function setSession(session) { if (session) localStorage.setItem('revive-session', JSON.stringify(session)); else localStorage.removeItem('revive-session'); }
export function assetUrl(path) { return path?.startsWith('/') ? API + path : (path || ''); }
export async function api(path, { method='GET', body, token, signal }={}) {
  const auth = token || getSession()?.access_token;
  const headers = { ...(auth ? {Authorization: `Bearer ${auth}`} : {}) };
  const form = body instanceof FormData;
  if (body !== undefined && !form) headers['Content-Type']='application/json';
  let res;
  try { res=await fetch(API+path,{method,headers,body: body === undefined ? undefined : form ? body : JSON.stringify(body),signal}); }
  catch { throw new Error('Cannot reach FastAPI backend. Start the backend on port 8000 and check VITE_API_BASE_URL.'); }
  let data;
  const ct=res.headers.get('content-type') || '';
  if (ct.includes('application/json')) data=await res.json();
  else if (res.ok) return res;
  else data={detail:await res.text()};
  if (!res.ok) {
    let info=data?.detail || data?.message || `Request failed: ${res.status}`;
    if (Array.isArray(info)) info=info.map(x=>`${x.loc?.join('.') || ''}: ${x.msg}`).join('; ');
    throw new Error(String(info));
  }
  return data;
}
export async function receiptDownload(id) {
  const token=getSession()?.access_token;
  const res=await fetch(API+`/api/pickups/${id}/receipt`,{headers:{Authorization:`Bearer ${token}`}});
  if(!res.ok) { let err=await res.json().catch(()=>({detail:'Receipt unavailable.'})); throw new Error(err.detail); }
  const blob=await res.blob();const url=URL.createObjectURL(blob);
  const a=document.createElement('a');a.href=url;a.download=`revive-donation-${id}.pdf`;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
}
