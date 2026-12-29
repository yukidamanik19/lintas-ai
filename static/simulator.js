
let S,tid=params.get('id')||'C001',role='pelanggan',search='',sequence=0,sending=false
const T=()=>S.threads.find(t=>t.id===tid)||S.threads[0]
const drafts={}
const draftKey=()=>tid+role
const initials=t=>esc(t.alias.split(' ').map(w=>w[0]).join('').slice(0,2))
const channels={Chat:'WhatsApp',Email:'Email',Telepon:'Telepon'}
async function load(stick=false){
 const n=++sequence
 const next=await api('inbox')
 if(n!==sequence)return
 const reset=S&&next.epoch!==S.epoch
 const prev=S&&T()
 if(reset){tid='C001';role='pelanggan';Object.keys(drafts).forEach(k=>delete drafts[k]);search=''}
 S=next
 if(!prev&&!params.get('id')&&S.last)tid=S.last
 if(!S.threads.some(t=>t.id===tid))tid='C001'
 if(!reset&&prev&&prev.stream_key===T().stream_key&&!stick&&S.threads.length===document.querySelectorAll('.contact').length){
  updateInfo();contacts();return
 }
 render(stick||reset||prev?.stream_key!==T().stream_key)
}
function updateInfo(){
 $('#clock').textContent=time(S.now)+' WIB'
 $('#modeNote').textContent=S.mode==='openai'?'Data fiktif · API berbayar':'Data fiktif · lokal'
}
function contacts(){
 const visible=S.threads.filter(t=>[t.alias,t.vehicle.unit,t.pic,channelName(t)].join(' ').toLowerCase().includes(search.toLowerCase()))
 $('#contacts').innerHTML=visible.map(t=>`<button class="contact ${tid===t.id?'on':''}" onclick="pick('${t.id}')"><span class="portrait">${initials(t)}</span><span class="grow"><b>${esc(t.alias)}</b><span>${esc(t.pic)} · ${t.vehicle.unit}</span><small>${channelIcon(t)} ${channelName(t)}</small></span></button>`).join('')||empty('Kontak tidak ditemukan.')
}
function pick(id,notify=true){
 if(!S?.threads.some(t=>t.id===id)||$('#modal').open)return
 tid=id;role='pelanggan';render(true)
 if(notify)otherPane('showCase',id)
}
function render(stick=true){
 const t=T(),v=t.vehicle,previous=$('#typing'),focused=previous===document.activeElement,start=previous?.selectionStart
 const scroll=$('#log')?.scrollTop||0
 let day=''
 $('#app').innerHTML=`<div class="simHeader row between"><div class="row"><span class="seal">${icon('MessagesSquare',21)}</span><div><h2>Simulator komunikasi</h2><small>${practice?'Latihan lokal':'Sesi utama'} · Kanal fiktif</small></div></div><div class="row"><a class="btn" href="${routeTo('/dashboard')}" target="_blank">Dashboard ${icon('ArrowUpRight',15)}</a><a class="btn primary" href="/demo" target="_blank">Demo lokal</a></div></div>
 <main class="simShell"><aside class="address"><div class="row between"><h3>Kontak</h3><button onclick="newThread()" aria-label="Kontak baru" class="flat">${icon('Plus')}</button></div><input id="filter" type="search" placeholder="Cari kontak atau unit" oninput="search=this.value;contacts()"><div id="contacts"></div></aside>
 <section class="console ${t.channel}"><div class="picker row"><select aria-label="Pilih kontak" onchange="pick(this.value)">${opts(Object.fromEntries(S.threads.map(x=>[x.id,x.alias+' · '+x.vehicle.unit+' · '+channelName(x)])),t.id)}</select><button aria-label="Percakapan baru" title="Percakapan baru" onclick="newThread()">${icon('Plus',17)}</button></div>
 <div class="identity row"><span class="portrait">${initials(t)}</span><div class="grow"><h3>${esc(t.pic)}</h3><small>${esc(t.alias)} · ${v.unit}</small></div><div class="channel">${channelIcon(t)} ${channelName(t)}<small>Simulasi</small></div></div>
 <div class="row between simClock"><span id="clock"></span><span id="modeNote"></span></div>
 ${t.channel!=='Chat'?`<div class="subject">${t.channel==='Email'?'Subjek · Layanan purnajual':'Transkrip panggilan'} · ${v.wo}</div>`:''}
 <div id="log">${t.messages.map(m=>{
 const head=day===m.at.slice(0,10)?'':`<div class="day">${fmt(m.at,true)}</div>`
 day=m.at.slice(0,10)
 return head+`<div class="msg ${m.role}" id="msg-${m.id}"><div class="bubble"><div class="body">${esc(m.text)}</div><div class="row meta">${esc(m.role==='staf'?'CC':t.pic)} · ${m.at.slice(11)} ${m.role==='staf'?icon('CheckCheck',14):''}</div></div></div>`
 }).join('')}</div>
 <div class="compose"><div class="row between"><div class="row switch">${['pelanggan','staf'].map((r,i)=>`<button class="${role===r?'chosen':''}" onclick="setRole('${r}')">${icon(i?'Headset':'UserRound',14)}${i?'CC':'Pelanggan'}</button>`).join('')}</div>
 <button onclick="examples()" class="link small">Contoh pesan</button></div>
 ${practice&&tid==='C001'?`<button class="next row between" onclick="suggest()"><span>${icon('PencilLine',14)} Contoh berikutnya</span><b>${esc(scenario()[2])} ${icon('ChevronRight',14)}</b></button>`:''}
 <div class="row entry"><textarea id="typing" aria-label="Isi pesan" maxlength="1400" rows="2" placeholder="${t.channel==='Telepon'?'Catat ucapan':t.channel==='Email'?'Tulis email':'Ketik pesan'} ${role}…" oninput="drafts[draftKey()]=this.value" onkeydown="if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();sendMessage()}"></textarea><button id="send" class="primary" aria-label="${role==='staf'?'Tinjau balasan':'Kirim pesan simulasi'}" onclick="sendMessage()">${icon(role==='staf'?'Check':'Send',17)}</button></div>
 <div class="row simFoot">${icon('ShieldCheck',13)}Hanya simulasi · tidak dikirim ke luar</div></div></section></main>`
 $('#filter').value=search;contacts();updateInfo()
 $('#typing').value=drafts[draftKey()]||''
 if(focused){$('#typing').focus();$('#typing').setSelectionRange(start,start)}
 const log=$('#log');log.scrollTop=stick?log.scrollHeight:scroll
}
function setRole(r){role=r;render(false);$('#typing').focus()}
function scenario(){
 const m=T().messages
 const book=[
 ['pelanggan','Mbak, stok kampas rem masih ada? Besok sore truk harus berangkat ke Jambi.','Tanya stok'],
 ['staf','Baik, Pak. Pengecekan kampas rem dijadwalkan besok pagi jam 8. Kami akan mengabari hasilnya.','Sampaikan rencana'],
 ['pelanggan','Siap, terima kasih Mbak.','Terima kasih'],
 ['staf','Pengecekan sudah selesai. Tim suku cadang sudah memverifikasi kecocokan dan stok kampas rem tersedia.','Beri hasil'],
 ['pelanggan','Baik, terima kasih atas informasinya.','Konfirmasi']]
 return book[Math.max(0,Math.min(m.length-2,book.length-1))]
}
function suggest(){const [r,text]=scenario();setRole(r);insert(text)}
function insert(s){$('#typing').value=s;drafts[draftKey()]=s;$('#typing').focus()}
function examples(){
 const choices=role==='pelanggan'?['Siap, terima kasih.','Apakah sudah ada kabar stoknya?','Bisa geser jadwal ke Jumat?','Mohon kirim ulang invoice dan cek stok filter oli.','Setelah servis rem tidak berfungsi.']:['Pemeriksaan dijadwalkan besok pukul 08.00.','Jadwal digeser menjadi lusa pukul 10.30.','Kami akan memberi kabar paling lambat besok jam 10.','Faktur sudah kami kirim ke alamat terdaftar.','Kami akan memberi kabar paling lambat besok pagi.']
 modal('Contoh pesan '+role,`<div class="stack">${choices.map((x,i)=>`<button class="sample" data-i="${i}">${esc(x)}</button>`).join('')}</div>`)
 document.querySelectorAll('.sample').forEach(b=>b.onclick=()=>{dismiss();insert(choices[b.dataset.i])})
}
function sendMessage(){
 const t=T(),text=$('#typing').value.trim()
 if(!text)return toast('Tulis pesan terlebih dahulu.',true)
 if(role==='staf'){
  modal('Tinjau balasan staf',`<p>${esc(t.pic)} · ${t.vehicle.unit} · ${channelName(t)}</p><p class="hint">${esc(text)}</p><small>Periksa setiap informasi sebelum mencatatnya di kanal simulasi.</small><div class="row end wrap"><button onclick="dismiss()">Koreksi</button><button id="confirm" class="primary">Setujui & kirim</button></div>`)
  $('#confirm').onclick=()=>submitMessage(t,'staf',text)
 }else submitMessage(t,'pelanggan',text)
}
async function submitMessage(t,sender,text){
 if(sending)return
 sending=true
 try{
  await api('ingest',{epoch:S.epoch,id:t.id,stream_key:t.stream_key,role:sender,text,approved:sender==='staf'})
  if(drafts[t.id+sender]?.trim()===text)delete drafts[t.id+sender]
  if(tid===t.id)role='pelanggan'
  if($('#modal').open)dismiss()
  await load(true)
  otherPane('showCase',t.id)
 }catch(e){if($('#modal').open)dismiss();toast(e.message,true);await load(true)}
 finally{sending=false}
}
function newThread(){
 modal('Percakapan baru',`<form id="new" class="stack"><label>Perintah kerja<select name="wo">${opts(Object.fromEntries(S.orders.map(o=>[o.wo,o.wo+' · '+o.unit+' · '+o.akun])))}</select></label>
 <label>Kontak fiktif<input required maxlength="36" name="pic" placeholder="Bu Rina"></label><label>Kanal simulasi<select name="channel">${opts(channels)}</select></label>
 <label>Pesan pelanggan atau transkrip<textarea name="text" required rows="3" maxlength="1400"></textarea></label><small>Hanya data fiktif. ${S.mode==='openai'?'Analisis berbayar melalui API OpenAI.':'Analisis lokal.'}</small><button class="primary">Buka percakapan</button></form>`)
 $('#new').onsubmit=async e=>{e.preventDefault()
 const r=await api('create',{epoch:S.epoch,...Object.fromEntries(new FormData(e.target))})
 dismiss();role='pelanggan';search='';tid=r.id;await load(true);otherPane('showCase',r.id)}
}
listenSelection('showChannel',id=>pick(id,false))
load(true).then(()=>watchChanges(()=>S.revision,()=>load(false)))
