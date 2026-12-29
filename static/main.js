
let S,tid='C001',page=embedded||params.has('id')?0:3,mode,filter='Semua',search='',pane=0,careFilter='Aktif'

const T=()=>S.threads.find(t=>t.id===tid)||S.threads[0]
const latest=t=>t.messages.at(-1)
const openNeeds=t=>t.cases.filter(c=>!c.closed)
const late=c=>!!c.late
const all=()=>S.threads.flatMap(t=>t.cases.map(c=>({...c,t})))
const menu=['Pantauan','Follow-up','Wawasan','Ringkasan']
const tone=v=>({'Perlu respons':'red','Perlu tindak lanjut':'amber','Menunggu pelanggan':'blue','Selesai':'green',Kritis:'red',Tinggi:'amber',Normal:'blue'}[v]||'')
const source=a=>a.source==='openai'?'OpenAI · API':a.source==='sample'?'OpenAI · rekaman':a.error?'Offline · API gagal':a.provisional?'Analisis lokal sementara':'Analisis offline'
const names={check_sparepart_stock:'Stok suku cadang',get_service_history:'Riwayat servis',get_available_service_slots:'Jadwal bengkel',search_service_guide:'Panduan layanan'}
const rail=(k,n=20)=>icon(k,n)
const spark=()=>`<svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor"><path d="M10 2c2 7 3 8 10 10-7 2-8 3-10 10-2-7-3-8-10-10C7 10 8 9 10 2M20 1l1 3 3 1-3 1-1 3-1-3-3-1 3-1z"/></svg>`
const ref=t=>({id:t.id,version:t.version})

let generation=0,channel='',follow=true,smallDetail=false,flash='',flashTimer
const critical=t=>openNeeds(t).some(c=>c.priority==='Kritis')
const groups=[
 ['Semua','Percakapan','MessagesSquare',()=>true,'navy'],
 ['Tinjau','Perlu respons','Headset',t=>t.workflow.respond,'rose'],
 ['Aktif','Perlu tindak lanjut','ListChecks',t=>t.workflow.chat==='Perlu tindak lanjut','gold'],
 ['Tunggu','Menunggu pelanggan','Clock3',t=>t.workflow.chat==='Menunggu pelanggan','teal']
]
async function load(stick=false){
 const gen=++generation
 const data=await api('state')
 if(gen!==generation)return
 const reset=S&&S.epoch!==data.epoch
 const arrived=S&&!reset&&S.incoming!==data.incoming&&data.last
 const old=S
 S=data;mode=S.mode
 if(reset){tid='C001';page=0;pane=0;filter='Semua';search='';channel='';follow=true;smallDetail=false}
 if(!old&&params.get('id'))tid=params.get('id')
 if(!old&&!params.get('id')&&S.last)tid=S.last
 if(arrived){
  flash=arrived;clearTimeout(flashTimer)
  flashTimer=setTimeout(()=>{flash='';document.querySelectorAll('.fresh').forEach(x=>x.classList.remove('fresh'))},3800)
  if(follow&&page===0&&!search&&!channel&&filter==='Semua'){tid=arrived;pane=0;stick=true}
 }
 if(!S.threads.some(t=>t.id===tid))tid='C001'
 render(stick)
}
function nav(n){if(n===0)smallDetail=false;page=n;render(true);window.scrollTo(0,0)}
function toggleFollow(){follow=!follow;render(false)}
function chooseGroup(k){filter=k;search='';channel='';const first=visible()[0];if(first&&!visible().some(t=>t.id===tid)){tid=first.id;pane=0}smallDetail=false;render(true)}
function render(stick=false){
 const listTop=$('#threads')?.scrollTop||0,panelTop=$('.panel')?.scrollTop||0,focus=document.activeElement?.id==='find',start=$('#find')?.selectionStart
 const overdue=all().filter(late).length
 $('#app').innerHTML=`<header><div class="inner row between"><div class="row logo"><img src="/favicon.svg" alt="" width="33">Lintas <em>AI</em><span>HINO &nbsp;/&nbsp; Customer Care</span></div>
 <nav class="row">${[3,0,1,2].map(i=>`<button class="${i===page?'selected':''}" onclick="nav(${i})">${icon(['MessagesSquare','ListChecks','ChartColumn','Layers'][i],16)}${menu[i]}${i===1&&overdue?`<span>${overdue}</span>`:''}</button>`).join('')}</nav>
 <div class="row shortcuts">${embedded?'':`<a class="btn small launch" href="${routeTo('/simulator')}" target="_blank">Simulator ${icon('ArrowUpRight',14)}</a><a class="btn small launch" href="/demo" target="_blank">Demo lokal</a>`}<button class="model" onclick="settings()"><i class="dot ${mode==='openai'?'live':''}"></i>${mode==='openai'?'OpenAI':'Offline'} ${icon('ChevronDown',14)}</button></div></div></header>
 <main class="inner"><div class="row between bar wrap"><div class="row"><h1>${['Pantauan pelanggan','Follow-up','Suara pelanggan','Ringkasan layanan'][page]}</h1>${!embedded?pill(practice?'Latihan lokal':'Simulasi','amber'):''}<span class="sync"><i class="dot live"></i><span>Tersinkron</span></span></div>
 <div class="row controls"><button class="flat muted" onclick="clockModal()">${icon('Clock3',16)} ${time(S.now)} WIB ${icon('ChevronDown',14)}</button><button class="plusTime" onclick="advance(1440)">${icon('ClockArrowUp',16)}+24 jam</button>${!embedded?`<button class="reset" onclick="resetDemo()" title="Ulangi demo" aria-label="Ulangi demo">${icon('RotateCcw',16)}</button>`:''}</div></div>
 <div id="view"></div></main>`
 if(page===0){
  $('#view').innerHTML=`<div class="ribbon">${groups.map(([k,title,ico,cond,col])=>`<button class="kpi ${col} ${filter===k?'chosen':''}" aria-pressed="${filter===k}" onclick="chooseGroup('${k}')"><span>${icon(ico,20)}</span><div><b>${S.threads.filter(cond).length}</b><small>${title}</small></div></button>`).join('')}</div>
  <section class="monitor ${smallDetail?'detail':''}">
  <section class="card watch"><div class="toolbar"><div class="row between"><h3>Percakapan pelanggan</h3><button class="pin ${follow?'on':''}" onclick="toggleFollow()" aria-pressed="${follow}" title="Pilih kasus secara otomatis saat pesan baru masuk">${icon('Activity',14)}${follow?'Ikuti terbaru':'Pilihan tetap'}</button></div>
  <div class="row filterLine"><div class="search row grow">${icon('Search',15)}<input id="find" type="search" placeholder="Cari pelanggan, unit, atau topik" aria-label="Cari kasus" oninput="search=this.value;applyFilters()"></div><select aria-label="Filter kanal" onchange="channel=this.value;applyFilters()">${opts({'':'Semua kanal',Chat:'WhatsApp',Email:'Email',Telepon:'Telepon'},channel)}</select></div></div>
  <div class="tableHead line casegrid"><span>Pelanggan</span><span>Kebutuhan</span><span>Sentimen</span><span>Status</span></div>
  <div id="threads"></div><div class="watchFoot row between"><span id="total"></span><span>Data sintetis · WIB</span></div></section>
  <aside class="card assistant" id="copilot"></aside></section>`
  if(visible().length&&!visible().some(t=>t.id===tid)){tid=visible()[0].id;pane=0}
  $('#find').value=search;list();inspector()
  if(!stick){$('#threads').scrollTop=listTop;$('.panel').scrollTop=panelTop}
  if(focus){$('#find').focus();$('#find').setSelectionRange(start,start)}
 }else if(page===1)tracker();else if(page===2)insights();else overview()
}
function info(t){
 const rows=openNeeds(t).sort(rank),c=rows[0]
 const title=critical(t)?'Eskalasi keselamatan':rows.length>1?rows.length+' kebutuhan':c?.topic||t.cases.filter(c=>!c.ignored).at(-1)?.topic||(t.workflow.positive?'Apresiasi layanan':'Informasi umum')
 const status=t.workflow.chat
 const detail=c?.late?'Janji terlewati':c?.confirm?'Cek hasil':c?.nudge?'Cek kabar':c?.due?time(c.due):time(latest(t).at)
 return {title,status,priority:c?.priority,sentiment:t.workflow.sentiment,detail}
}
function visible(){
 const test=groups.find(g=>g[0]===filter)[3]
 const score=t=>critical(t)?-3:t.id===S.last?-2:openNeeds(t).some(late)?-1:t.workflow.respond?0:openNeeds(t).length?1:2
 return S.threads.filter(t=>test(t)&&(!channel||channel===t.channel)&&[t.alias,t.pic,t.vehicle.wo,t.vehicle.unit,t.vehicle.cabang,t.vehicle.model,info(t).title,...t.cases.map(c=>c.topic),...t.cases.map(c=>c.id)].join(' ').toLowerCase().includes(search.toLowerCase())).sort((a,b)=>score(a)-score(b)||latest(b).at.localeCompare(latest(a).at))
}
function applyFilters(){
 const options=visible()
 if(options.length&&!options.some(t=>t.id===tid)){tid=options[0].id;pane=0;inspector()}
 list()
}
function list(){
 const records=visible()
 $('#copilot').classList.toggle('noChoice',!records.length)
 $('#total').textContent=records.length+' dari '+S.threads.length+' percakapan'
 $('#threads').innerHTML=records.map(t=>{
 const {title,status,priority,sentiment,detail}=info(t)
 return `<button data-case="${t.id}" class="casegrid record ${tid===t.id?'picked':''} ${flash===t.id?'fresh':''}" onclick="selectThread('${t.id}')">
 <span><b>${esc(t.alias)}</b><small class="chan ${t.channel}">${channelIcon(t)} ${channelName(t)} · ${t.vehicle.unit}</small></span>
 <span><b>${esc(title)}</b><small>${esc(latest(t).role==='staf'?'Pesan terakhir dari CC':'Pesan dari pelanggan')}</small></span>
 <span><b>${esc(sentiment)}</b><small>${priority?'Prioritas '+priority.toLowerCase():t.vehicle.wo}</small></span>
 <span>${pill(status,tone(status))}<small class="${openNeeds(t).some(late)?'warning':''}">${detail}</small></span></button>`
 }).join('')||empty('Tidak ada kasus yang sesuai.')
}
function selectThread(k,n=0,notify=true){
 if(!S.threads.some(t=>t.id===k)||$('#modal').open)return
 if(page!==0){filter='Semua';channel='';search=''}
 tid=k;pane=n;page=0;smallDetail=true;render(false)
 $('.panel').scrollTop=0
 if(notify)otherPane('showChannel',k)
}
function focusMessage(id){
 const t=T()
 modal('Bukti komunikasi',`<div class="stack"><div class="hint">${channelIcon(t)} ${channelName(t)} simulasi · ${esc(t.alias)} · ${t.vehicle.wo}<br>Salinan baca saja · ${t.messages.length} pesan</div>${t.messages.map(m=>`<div id="proof-${m.id}" class="proof ${m.id===id?'marked':''}"><small>${m.id} · ${time(m.at)} WIB · ${esc(m.role==='staf'?'Staf':t.pic)}</small><p>${esc(m.text)}</p></div>`).join('')}</div>`)
 requestAnimationFrame(()=>$('#proof-'+(id||latest(t).id))?.scrollIntoView({block:'center'}))
}
const running=new Proxy({},{get:(obj,id)=>S.threads.find(t=>t.id===id&&S.busy.includes(t.version))?.version})
const timers=new Proxy({},{get:(obj,id)=>S.waiting.includes(id)})
async function analyze(t=T()){
 if(running[t.id])return
 try{await api('analyze',ref(t))}finally{await load(false)}
}
function settings(){
 modal('Mode analisis',`<div class="stack"><p>Pilihan berlaku untuk simulator dan dashboard di ${practice?'sesi latihan lokal':'sesi utama'}.</p>
 <label>Mesin analisis<select id="mode">${opts(S.ready?{openai:'OpenAI · Responses API',offline:'Offline · klasifikasi lokal'}:{offline:'Offline · klasifikasi lokal'},mode)}</select></label>
 <small>${S.ready?'API tersedia.':'API belum aktif. Atur kunci pada server dan mulai ulang.'}</small>
 <p class="hint">Mode API menggunakan token berbayar saat analisis manual atau ${S.delay} detik setelah pesan terakhir. Gunakan data fiktif. Beralih ke offline membatalkan antrean. Permintaan yang sudah dikirim masih bisa dikenai biaya.</p>
 <button class="primary" onclick="setMode()">Simpan mode</button></div>`)
}
async function setMode(){
 await api('mode',{mode:$('#mode').value});dismiss();await load(false);toast('Mode tersimpan untuk kedua tampilan.')
}
listenSelection('showCase',k=>{if(S&&follow&&!$('#modal').open){search='';filter='Semua';channel='';if(S.threads.some(t=>t.id===k))selectThread(k,0,false)}})

function clockModal(){
 modal('Waktu simulasi · WIB',`<p>${time(S.now)} WIB. Jeda tidak menutup kasus. Jam berubah hanya melalui kontrol ini.</p><div class="row wrap">${[[30,'30 menit'],[60,'1 jam'],[1090,'18 jam 10 menit'],[1440,'24 jam'],[10080,'7 hari']].map(([n,x])=>`<button onclick="advance(${n})">+${x}</button>`).join('')}</div>`)
}
async function advance(minutes){
 await api('advance',{minutes})
 if($('#modal').open)dismiss()
 await load(false)
 toast(`Jam simulasi ${time(S.now)} WIB · ${all().filter(late).length} janji kabar terlewati`)
}
