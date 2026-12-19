import React,{useEffect,useState} from 'react';
import {Link,useNavigate} from 'react-router-dom';
import {api,getSession,setSession} from '../lib/api';
import ReviveWorkbench from '../components/ReviveWorkbench';
import Marketplace from '../components/Marketplace';
import PickupPanel from '../components/PickupPanel';
import './Dashboard.css';
import '../components/Phase2.css';

const BASIC_MENU=[{name:'Dashboard',icon:'🏠'},{name:'Smart Revive',icon:'✨'},{name:'Browse Items',icon:'🔍'},{name:'My Resale Listings',icon:'🏷️'},{name:'My Pickups',icon:'🚚'},{name:'My Profile',icon:'👤'}];
export default function Dashboard(){
 const navigate=useNavigate();const [session,setLocalSession]=useState(getSession());
 const [sidebarOpen,setSidebarOpen]=useState(()=>window.innerWidth>750);
 const [active,setActive]=useState(()=>{const p=new URLSearchParams(window.location.search);return ['smart','donate'].includes(p.get('section'))?'Smart Revive':p.get('section')==='browse'?'Browse Items':'Dashboard'});
 const [items,setItems]=useState([]),[pickupCount,setPickupCount]=useState(0),[health,setHealth]=useState('Checking API…'),[inquiries,setInquiries]=useState([]);
 const user=session?.user;const menus=user?.role==='organisation'?[{name:'Dashboard',icon:'🏠'},{name:'Organization Inbox',icon:'📦'},{name:'My Profile',icon:'👤'}]:[...BASIC_MENU,...(user?.role==='admin'?[{name:'Organization Inbox',icon:'📦'}]:[])];
 function go(name){setActive(name);if(window.innerWidth<=750)setSidebarOpen(false)}
 useEffect(()=>{api('/api/health').then(()=>setHealth('Connected to FastAPI')).catch(()=>setHealth('Backend offline — start port 8000'));},[]);
 useEffect(()=>{if(!user)return; api('/api/auth/me').then(d=>{if(d?.user?.id!==user.id)throw new Error('Wrong session')}).catch(()=>{setSession(null);setLocalSession(null)});},[user?.id]);
 useEffect(()=>{if(!user)return;api('/api/items/mine').then(d=>setItems(d.items||[])).catch(()=>{});api('/api/pickups/mine').then(d=>setPickupCount(d.pickups?.length||0)).catch(()=>{});api('/api/marketplace/inquiries').then(d=>setInquiries(d.inquiries||[])).catch(()=>{});},[user?.id,active]);
 function logout(){api('/api/auth/logout',{method:'POST'}).catch(()=>{});setSession(null);setLocalSession(null);navigate('/login')}
 return <div className={`dashboard-page ${sidebarOpen?'sidebar-open':'sidebar-collapsed'}`}>
   {sidebarOpen&&<button className="sidebar-backdrop" aria-label="Close sidebar" onClick={()=>setSidebarOpen(false)}/>}
   <aside id="dashboard-sidebar" className="dashboard-sidebar"><Link to="/" className="dashboard-logo">ReVive <span>AI ♻</span></Link><p className="sidebar-heading">MAIN MENU</p>
     <nav className="sidebar-menu" aria-label="Dashboard navigation">{menus.map(m=><button key={m.name} type="button" className={`sidebar-link ${active===m.name?'active':''}`} onClick={()=>go(m.name)}><span>{m.icon}</span>{m.name}</button>)}</nav>
     <div className="sidebar-bottom"><div className="sidebar-help"><span>🌿</span><h4>Make a Difference!</h4><p>Reuse, Repair, Donate, Recycle or Resell responsibly.</p></div><button className="sidebar-logout" style={{border:'none',background:'transparent',cursor:'pointer',width:'100%',textAlign:'left'}} onClick={user?logout:()=>navigate('/login')}>{user?'↪ Sign Out':'↪ Sign In'}</button><Link to="/" className="sidebar-logout">← Back to Home</Link></div>
   </aside>
   <main className="dashboard-main"><header className="dashboard-navbar"><div className="dashboard-nav-left"><button className="sidebar-toggle" aria-label="Toggle menu" aria-controls="dashboard-sidebar" aria-expanded={sidebarOpen} onClick={()=>setSidebarOpen(p=>!p)}>☰</button><div><h2>{active}</h2><p>{health}</p></div></div><div className="dashboard-user"><span className="notification-icon">🌱</span><div className="user-avatar">{user?.name?.slice(0,1)?.toUpperCase()||'G'}</div><div className="user-details"><h4>{user?.name||'Guest Demo'}</h4><p>{user?.role||'Guest'}</p></div></div></header>
   {active==='Dashboard'?<div className="dashboard-content"><section className="dashboard-welcome"><div><p className="welcome-label">YOUR SMART SUSTAINABILITY JOURNEY</p><h1>Give every item a second life 🌱</h1><p>One photograph can lead to five intelligent choices — and an actual next step.</p><button className="welcome-button" onClick={()=>go('Smart Revive')}>Start Smart Revive →</button></div><div className="welcome-illustration">🌱</div></section>
     <div className="dashboard-stats"><div className="stat-card"><span className="stat-icon green">📦</span><div><p>My saved items</p><h2>{items.length}</h2></div></div><div className="stat-card"><span className="stat-icon blue">🚚</span><div><p>Pickup requests</p><h2>{pickupCount}</h2></div></div><div className="stat-card"><span className="stat-icon orange">🏷️</span><div><p>Possible actions</p><h2>5</h2></div></div><div className="stat-card"><span className="stat-icon purple">🧠</span><div><p>AI + local matching</p><h2>R1 / R2</h2></div></div></div>
     <section className="dashboard-section"><div className="section-heading"><h2>Quick Actions</h2><p>Choose a sustainability activity</p></div><div className="quick-actions">{[['✨','Smart Item Journey','Upload an item, analyze and choose a safe option.','Smart Revive'],['🔍','Browse Resale Listings','Discover reusable goods and contact sellers.','Browse Items'],['🚚','Track Pickups','See request status and download donation receipts.','My Pickups']].map(([icon,title,desc,target])=><button className="action-card" onClick={()=>go(target)} key={title}><div className="action-icon">{icon}</div><h3>{title}</h3><p>{desc}</p><span>Open →</span></button>)}</div></section>
     {user?.role==='organisation'&&<button className="welcome-button" onClick={()=>go('Organization Inbox')}>Open demo organization inbox →</button>}
     {!user&&<div className="phase-status">Guest demo allows viewing. <Link to="/login">Sign in</Link> to create pickup requests, post listings or save items. The sandbox demo accounts are listed in README.</div>}
     <section className="impact-banner"><div><h2>🌍 From recommendation to real action</h2><p>R1 item recognition and recommendations · R2 nearby partners and pickup workflow</p></div><span>♻️</span></section></div>
     : active==='Smart Revive'?<div className="dashboard-content"><ReviveWorkbench onNavigate={go}/></div>
     :active==='Browse Items'?<div className="dashboard-content"><Marketplace onNavigate={go}/></div>
     :active==='My Resale Listings'?<div className="dashboard-content"><Marketplace mine onNavigate={go}/></div>
     :active==='My Pickups'?<div className="dashboard-content">{user?<PickupPanel/>:<div className="phase-panel">Please <Link to="/login">log in</Link> to see your requests.</div>}</div>
     :active==='Organization Inbox'?<div className="dashboard-content"><PickupPanel organisation/></div>
     :active==='My Profile'?<div className="dashboard-content"><div className="phase-panel"><h2>My Profile</h2>{user?<><p><strong>Name:</strong> {user.name}</p><p><strong>Email:</strong> {user.email}</p><p><strong>Role:</strong> {user.role}</p><h3>Resale inquiries from buyers</h3>{inquiries.length?inquiries.map(i=><p key={i.id}><b>{i.title}</b> – {i.buyer}: {i.message}</p>):<p>No inquiries received yet.</p>}</>:<p><Link to="/register">Register</Link> or <Link to="/login">log in</Link> to see your profile.</p>}</div></div>:null}
   </main>
 </div>
}
