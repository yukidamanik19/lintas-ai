
const params=new URLSearchParams(location.search),embedded=window.self!==window.top,practice=location.pathname==='/demo'||params.get('latihan')==='1'
const routeTo=path=>path+(practice?'?latihan=1':'')
const channelName=t=>t.channel==='Chat'?'WhatsApp':t.channel
const channelIcon=t=>icon({Chat:'MessageSquare',Telepon:'Phone',Email:'Mail'}[t.channel]||'MessageSquare',15)
document.body.classList.toggle('embedded',embedded)
const $=s=>document.querySelector(s)
const icon=(k,n=18)=>`<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${symbols[k]||''}</svg>`
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const opts=(arr,s)=>Object.entries(Array.isArray(arr)?Object.fromEntries(arr.map(a=>[a,a])):arr).map(([k,v])=>`<option value="${esc(k)}" ${k===s?'selected':''}>${esc(v)}</option>`).join('')
const fmt=(x,year=false)=>new Date(x.slice(0,10)+'T12:00:00').toLocaleDateString('id-ID',{day:'numeric',month:'short',...(year?{year:'numeric'}:{})})
const time=x=>fmt(x)+' · '+x.slice(11,16)
const rp=x=>'Rp'+(+x).toLocaleString('id-ID')
const pill=(s,c='')=>`<span class="pill ${c}">${esc(s)}</span>`
const dl=(file,title)=>`<a class="btn small" href="${file}" download>${icon('Download',15)}${title||file}</a>`
function table(head,rows,cls=''){
return `<div class="scroll"><table class="${cls}"><thead><tr>${head.map(k=>`<th>${k}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
let timer
function toast(s,bad=false){
let n=$('#toast');n.textContent=s;n.hidden=false;n.className=bad?'bad':'';clearTimeout(timer);timer=setTimeout(()=>n.hidden=true,4300)
}
async function api(p,data){
 const r=await fetch('/api/'+(practice?'latihan/':'')+p,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 const out=await r.json()
 if(!r.ok)throw Error(out.error||'Muat ulang dan coba lagi.')
 return out
}
window.onunhandledrejection=e=>{let err=$('#modal[open] .error');if(err)err.textContent=e.reason.message;else toast(e.reason.message,true)}
function modal(title,body){
 const m=$('#modal')
 m.innerHTML=`<div class="row between"><h2>${title}</h2><button type="button" class="flat" aria-label="Tutup" onclick="dismiss()">${icon('X')}</button></div>${body}<div role="alert" class="error"></div>`
 if(!m.open)m.showModal()
}
function dismiss(){$('#modal').close()}
function resetDemo(){modal('Ulangi demo?',`<p>Semua perubahan pada ${practice?'sesi latihan lokal':'sesi utama'} akan dihapus. Data awal dan model tetap tersedia.</p><div class="row end"><button onclick="dismiss()">Batal</button><button class="primary" onclick="clearDemo()">Kembalikan data awal</button></div>`)}
async function clearDemo(){await api('reset',{});location.reload()}
function empty(t){return `<div class="empty">${icon('Inbox',30)}<p>${t}</p></div>`}


function watchChanges(current,changed){
 let busy=false
 async function check(){
  if(busy)return
  busy=true
  try{
   const p=await api('pulse')
   if(p.revision!==current()&&!$('#modal')?.open)await changed(p)
   document.body.classList.remove('disconnected')
  }catch(e){document.body.classList.add('disconnected')}
  finally{busy=false}
 }
 setInterval(check,900)
 document.addEventListener('visibilitychange',check)
 window.addEventListener('focus',check)
 $('#modal')?.addEventListener('close',check)
}
function otherPane(kind,id){
 if(embedded)parent.postMessage({kind,id},location.origin)
}
function listenSelection(kind,fn){
 window.addEventListener('message',e=>{
  if(embedded&&e.source===parent&&e.origin===location.origin&&e.data?.kind===kind&&/^C\d+$/.test(e.data.id))fn(e.data.id)
 })
}
