const state = { token: null, user: null };
const el = (id) => document.getElementById(id);

function setAuthUI(loggedIn) {
  el('auth-section').classList.toggle('hidden', loggedIn);
  el('app-section').classList.toggle('hidden', !loggedIn);
  if (loggedIn) {
    el('welcome').textContent = `Welcome, ${state.user?.name || ''}`;
    if (state.user?.role === 'admin') el('admin-section').classList.remove('hidden'); else el('admin-section').classList.add('hidden');
    loadMyShifts(); loadAdminData(); setCsvLink();
  }
}

function api(path, opts={}){
  opts.headers = opts.headers || {};
  if (!opts.headers['Content-Type'] && !(opts.body instanceof FormData)) opts.headers['Content-Type'] = 'application/json';
  if (state.token) opts.headers['Authorization'] = `Bearer ${state.token}`;
  return fetch(path, opts).then(async r => { const data = await r.json().catch(()=>({})); if(!r.ok) throw data; return data; });
}

function getGeo(){ return new Promise(resolve => { if(!navigator.geolocation) return resolve({}); navigator.geolocation.getCurrentPosition(
  pos => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }), () => resolve({})
); }); }

function setCsvLink(){ const today = new Date().toISOString().slice(0,10); el('csvLink').href = `/api/export.csv?start=${today}T00:00:00&end=${today}T23:59:59`; }

async function login(){
  el('authMsg').textContent = '';
  try{
    const res = await api('/api/login',{method:'POST', body: JSON.stringify({email: el('email').value.trim().toLowerCase(), password: el('password').value})});
    state.token = res.access_token; state.user = res.user;
    localStorage.setItem('tt_token', state.token); localStorage.setItem('tt_user', JSON.stringify(state.user));
    setAuthUI(true);
  }catch(e){ el('authMsg').textContent = e.error || 'Login failed'; }
}

function logout(){ state.token=null; state.user=null; localStorage.removeItem('tt_token'); localStorage.removeItem('tt_user'); setAuthUI(false); }

async function clockIn(){ el('statusMsg').textContent='Clocking in...'; const geo=await getGeo(); try{ const res=await api('/api/clock-in',{method:'POST', body: JSON.stringify(geo)}); el('statusMsg').textContent=`Clocked in at ${new Date(res.clock_in_utc).toLocaleString()}`; loadMyShifts(); }catch(e){ el('statusMsg').textContent=e.error||'Error'; } }
async function clockOut(){ el('statusMsg').textContent='Clocking out...'; const geo=await getGeo(); try{ const res=await api('/api/clock-out',{method:'POST', body: JSON.stringify(geo)}); el('statusMsg').textContent=`Clocked out. Net: ${res.net_minutes} min`; loadMyShifts(); }catch(e){ el('statusMsg').textContent=e.error||'Error'; } }
async function breakStart(){ el('statusMsg').textContent='Starting break...'; const geo=await getGeo(); try{ await api('/api/break-start',{method:'POST', body: JSON.stringify(geo)}); el('statusMsg').textContent='Break started.'; loadMyShifts(); }catch(e){ el('statusMsg').textContent=e.error||'Error'; } }
async function breakEnd(){ el('statusMsg').textContent='Ending break...'; const geo=await getGeo(); try{ await api('/api/break-end',{method:'POST', body: JSON.stringify(geo)}); el('statusMsg').textContent='Break ended.'; loadMyShifts(); }catch(e){ el('statusMsg').textContent=e.error||'Error'; } }
async function saveNote(){ try{ await api('/api/note',{method:'POST', body: JSON.stringify({note: el('note').value})}); el('statusMsg').textContent='Note saved.'; }catch(e){ el('statusMsg').textContent=e.error||'Error'; } }

async function loadMyShifts(){ const tb=el('shiftsTable').querySelector('tbody'); tb.innerHTML=''; try{ const res=await api('/api/me/shifts'); for(const s of res.shifts){ const tr=document.createElement('tr'); tr.innerHTML=`<td>${s.id}</td><td>${s.clock_in_utc?new Date(s.clock_in_utc).toLocaleString():''}</td><td>${s.clock_out_utc?new Date(s.clock_out_utc).toLocaleString():''}</td><td>${s.break_minutes}</td><td>${s.net_minutes}</td><td>${s.outside_geofence?'🚩':''}</td>`; tb.appendChild(tr);}} catch(e){} }

async function createEmployee(){ const data={name:el('newName').value.trim(), email:el('newEmail').value.trim(), password:el('newPass').value, role:el('newRole').value}; if(!data.name||!data.email||!data.password){ el('adminMsg').textContent='All fields required.'; return;} try{ await api('/api/register',{method:'POST', body: JSON.stringify(data)}); el('newName').value=''; el('newEmail').value=''; el('newPass').value=''; el('adminMsg').textContent='Employee created.'; loadAdminData(); }catch(e){ el('adminMsg').textContent=e.error||'Error'; } }

async function loadAdminData(){ if(state.user?.role!=='admin') return;
  try{ const res=await api('/api/admin/employees'); const tb=el('empTable').querySelector('tbody'); tb.innerHTML=''; res.employees.forEach(u=>{ const tr=document.createElement('tr'); tr.innerHTML=`<td>${u.name}</td><td>${u.email}</td><td>${u.role}</td><td>${u.active?'Yes':'No'}</td><td><button data-id="${u.id}" data-active="${u.active?0:1}">${u.active?'Deactivate':'Activate'}</button></td>`; tb.appendChild(tr);});
    tb.querySelectorAll('button').forEach(b=>b.addEventListener('click', async ev=>{ const user_id=ev.target.getAttribute('data-id'); const active=ev.target.getAttribute('data-active')==='1'; try{ await api('/api/admin/employee/activate',{method:'POST', body: JSON.stringify({user_id, active})}); loadAdminData(); }catch(e){ el('adminMsg').textContent=e.error||'Error'; }}));
  }catch(e){}
  try{ if(!el('overviewDate').value) el('overviewDate').value=new Date().toISOString().slice(0,10); await refreshOverview(); }catch(e){}
}
async function refreshOverview(){ if(state.user?.role!=='admin') return; const date=el('overviewDate').value||new Date().toISOString().slice(0,10); try{ const res=await api(`/api/admin/overview?date=${date}`); const tb=el('overviewTable').querySelector('tbody'); tb.innerHTML=''; res.shifts.forEach(s=>{ const tr=document.createElement('tr'); tr.innerHTML=`<td>${s.id}</td><td>${s.user.name}</td><td>${s.clock_in_utc?new Date(s.clock_in_utc).toLocaleString():''}</td><td>${s.clock_out_utc?new Date(s.clock_out_utc).toLocaleString():''}</td><td>${s.break_minutes}</td><td>${s.net_minutes}</td><td>${s.note||''}</td><td>${s.outside_geofence?'🚩':''}</td>`; tb.appendChild(tr);});} catch(e){} }

el('loginBtn').addEventListener('click', login);
el('logoutBtn').addEventListener('click', logout);
el('clockInBtn').addEventListener('click', clockIn);
el('clockOutBtn').addEventListener('click', clockOut);
el('breakStartBtn').addEventListener('click', breakStart);
el('breakEndBtn').addEventListener('click', breakEnd);
el('saveNoteBtn').addEventListener('click', saveNote);
el('createEmpBtn').addEventListener('click', createEmployee);
el('refreshOverviewBtn').addEventListener('click', refreshOverview);

(function init(){ const t=localStorage.getItem('tt_token'); const u=localStorage.getItem('tt_user'); if(t&&u){ state.token=t; state.user=JSON.parse(u); setAuthUI(true);} else { setAuthUI(false);} })();