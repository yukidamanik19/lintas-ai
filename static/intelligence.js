
const severity=c=>c.closed?9:c.priority==='Kritis'?0:c.late?1:c.stage==='Perlu respons'?2:c.nudge?3:c.confirm?4:c.priority==='Tinggi'?5:c.stage==='Menunggu pelanggan'?7:6
const rank=(a,b)=>severity(a)-severity(b)||(a.due||a.reminder||'9999').localeCompare(b.due||b.reminder||'9999')
const activeRows=()=>all().filter(c=>!c.closed).sort(rank)
const download=()=>dl(practice?'/api/latihan/export':'/api/export','Ekspor CSV')
const stamp=p=>p?.when?time(p.when)+' WIB':p?.date?fmt(p.date)+' · jam belum pasti':'Tanpa jam pasti'
const promiseTime=c=>c.closed?'Selesai':c.notice?stamp(c.notice):'Tanpa janji waktu'
const hintText=c=>c.late?'Janji kabar terlewati':c.confirm?'Periksa hasil':c.nudge?'Cek kabar sekarang':c.notice?'Janji memberi kabar':c.reference?'Waktu layanan':c.stage==='Perlu respons'?'Balas pelanggan':c.stage==='Menunggu pelanggan'?'Menunggu informasi':'Pantau permintaan'
function timeBox(c){
 if(c.closed)return ''
 const ref=c.reference,p=c.notice
 const line=(m,label,tone)=>`<button class="promise ${tone}" onclick="focusMessage('${m.mid}')"><span class="row between"><strong>${label}</strong>${icon('ChevronRight',13)}</span><span>${stamp(m)}</span></button>`
 const plan=c.plan&&!ref&&!p?`<button class="promise blue" onclick="focusMessage('${c.plan.mid}')"><b>Komitmen CC</b><span>“${esc(c.plan.text)}”</span></button>`:''
 return plan+(ref?line(ref,c.nudge?'Pengingat · cek hasil':'Waktu layanan · pengingat',c.nudge?'amber':'blue'):'')+
 (p?line(p,c.late?'Janji kabar terlewati':'Janji memberi kabar',c.late?'red':'blue'):c.confirm?'<div class="confirmed">Hasil terdeteksi · perlu konfirmasi CC</div>':'')
}
function needCard(c,detail=false){
 const t=T(),locked=t.analysis.provisional||running[t.id]===t.version
 const act=(kind,label,cl='')=>`<button ${locked?'disabled':''} class="${cl}" onclick="careDialog('${c.id}','${kind}')">${label}</button>`
 const proof=c.evidence.map(id=>`<button title="${esc(t.messages.find(m=>m.id===id)?.text)}" onclick="focusMessage('${id}')">${id}</button>`).join('')
 return `<section class="proposal need"><div class="row between">${pill(c.label,'blue')}${pill(c.priority,tone(c.priority))}</div>
 <h3>${esc(c.topic)}</h3>
 ${detail?`<div>${pill(c.stage,tone(c.stage))}</div>`:''}
 ${timeBox(c)}
 ${c.closed?`<div class="hint">${esc(c.result)}</div><small>${time(c.closed)} · ${c.id}</small>`:`<p>${esc(c.step)}</p>`}
 ${c.memo?`<p class="memo"><b>Catatan CC</b><br>${esc(c.memo)}</p>`:''}
 <div class="refs row wrap"><small>Bukti</small>${proof}</div>
 ${c.closed?'':`<div class="row wrap actions">${act('memo','Catatan CC')}${act('finish','Tandai selesai',c.confirm?'primary':'')}</div>`}
 ${detail?`<small>${c.id} · Terdeteksi ${time(c.opened)} WIB</small>
 ${c.commitments.length?`<details><summary>Riwayat janji (${c.commitments.length})</summary>${c.commitments.map(p=>`<p><button class="link" onclick="focusMessage('${p.mid}')">${p.mid}</button> ${esc(p.status)} · ${stamp(p)}${p.end?'<br>Dicatat pada '+time(p.end):''}</p>`).join('')}</details>`:''}`:''}</section>`
}
function analysisCards(t){
 const list=openNeeds(t).sort(rank),w=t.workflow
 if(!list.length)return `<div class="proposal simple"><h3>${w.respond?'Klarifikasi pelanggan':w.positive?'Apresiasi layanan':t.cases.length?'Pemantauan selesai':'Belum ada kebutuhan aktif'}</h3><p>${esc(w.action)}</p>${t.cases.length?'<button onclick="switchPane(1)">Lihat riwayat kebutuhan</button>':''}</div>`
 if(list.length===1)return needCard(list[0])
 return `<div class="proposal"><h3>${list.length} kebutuhan aktif</h3><p>${esc(w.action)}</p>
 ${list.map(c=>`<div class="compactNeed"><b>${esc(c.topic)}</b><small>${esc(c.stage)} · ${esc(hintText(c))}</small>${c.due?`<small>${promiseTime(c)}</small>`:''}</div>`).join('')}
 <button onclick="switchPane(1)">${icon('ListChecks',16)}Lihat kebutuhan</button></div>`
}
function careDialog(id,kind){
 const c=all().find(x=>x.id===id),t=c.t,finish=kind==='finish',ignore=kind==='ignore'
 const title=finish?'Tandai selesai':ignore?'Abaikan deteksi keliru':'Catatan Customer Care'
 const last=t.messages.filter(m=>c.evidence.includes(m.id)).at(-1)
 modal(title,`<form class="stack" id="care"><div class="hint"><b>${esc(t.alias)} · ${esc(c.topic)}</b><br>${c.id} · ${esc(c.stage)}</div>
 ${last?`<div class="proof"><small>${last.id} · ${last.role==='staf'?'CC':esc(t.pic)} · ${time(last.at)}</small><p>${esc(last.text)}</p></div>`:''}
 ${finish?`<label class="row verify"><input name="verified" type="checkbox" required> Kebutuhan sudah terpenuhi atau dibatalkan dan hasilnya sudah dikonfirmasi kepada pelanggan.</label>`:
 ignore?'<p>Gunakan hanya bila permintaan terdeteksi keliru. Riwayat tetap tersedia di Aktivitas.</p>':
 `<label>Prioritas bagi CC<select name="priority">${opts(c.priority==='Kritis'?['Kritis']:S.levels,c.priority)}</select></label>`}
 <label>${finish?'Bukti dan hasil konfirmasi':ignore?'Alasan mengabaikan':'Catatan internal'}<textarea required name="note" rows="3" maxlength="600" placeholder="${finish?'Misalnya, pelanggan sudah menerima salinan invoice.':ignore?'Jelaskan kekeliruannya…':'Catat informasi yang sudah diperiksa…'}"></textarea></label>
 <small>Catatan ini hanya tersimpan di Lintas AI. Tidak ada pesan yang dikirim.</small>
 <div class="row between wrap">${!finish&&!ignore&&c.priority!=='Kritis'?`<button type="button" class="link small" onclick="dismiss();careDialog('${id}','ignore')">Deteksi keliru</button>`:''}<div class="row end"><button type="button" onclick="dismiss()">Batal</button><button class="primary">${finish?'Konfirmasi selesai':ignore?'Abaikan':'Simpan catatan'}</button></div></div></form>`)
 const form=$('#care')
 form.onsubmit=async e=>{
  e.preventDefault()
  const data=Object.fromEntries(new FormData(form))
  await api('care',{...ref(t),case:id,kind,...data,verified:data.verified==='on'})
  dismiss();await load(false);toast(finish?'Penyelesaian dikonfirmasi oleh CC.':'Perubahan tersimpan di Lintas.')
 }
}
function goTracker(k){careFilter=k;nav(1)}
function tracker(){
 const filters={Aktif:c=>!c.closed,'Janji terlewati':late,'Cek kabar':c=>c.nudge,'Cek hasil':c=>c.confirm,'Menunggu pelanggan':c=>c.stage==='Menunggu pelanggan',Selesai:c=>c.closed}
 const data=all().filter(c=>!c.ignored&&filters[careFilter](c)).sort(rank)
 $('#view').innerHTML=`<section class="card pad stack"><div class="row between wrap"><h2>${data.length} kebutuhan pelanggan</h2>${download()}</div>
 <div class="filters row wrap">${Object.keys(filters).map(k=>`<button class="${careFilter===k?'current':''}" onclick="goTracker('${k}')">${k}</button>`).join('')}</div>
 ${data.length?table(['Pelanggan','Kebutuhan','Status CC','Waktu layanan','Janji memberi kabar',''],data.map(c=>[
 `<button class="link" onclick="selectThread('${c.t.id}',1)">${esc(c.t.alias)}</button><small class="block">${c.id}</small>`,esc(c.topic),pill(c.stage,tone(c.stage)),c.reference?stamp(c.reference)+(c.nudge?'<small class="block warning">Cek kabar</small>':''):'—',`<b class="${c.late?'warning':''}">${c.notice?promiseTime(c):'—'}</b><small class="block">${c.late?'Terlewati':c.confirm?'Cek hasil':''}</small>`,`<button onclick="selectThread('${c.t.id}',1)">${c.closed?'Riwayat':'Lihat bukti'}</button>`])):empty('Tidak ada kebutuhan dalam filter ini.')}
 <small>Waktu layanan menjadi pengingat bagi CC untuk menanyakan hasil. Hanya janji CC yang menyebut waktu pemberian kabar secara jelas yang bisa ditandai terlewati.</small></section>`
}
function overview(){
 const active=activeRows(),due=active.filter(late),checks=active.filter(c=>c.nudge),reply=S.threads.filter(t=>t.workflow.respond)
 const kpis=[['Perlu respons',reply.length,'MessagesSquare','navy',"chooseGroup('Tinjau');nav(0)"],['Kebutuhan terbuka',active.length,'ListChecks','teal',"goTracker('Aktif')"],['Pengingat layanan',checks.length,'Clock3','gold',"goTracker('Cek kabar')"],['Janji terlewati',due.length,'Clock3','rose',"goTracker('Janji terlewati')"]]
 const notices=active.filter(c=>c.notice||c.reference||c.plan)
 $('#view').innerHTML=`<div class="ribbon">${kpis.map(([label,n,i,col,fn])=>`<button class="kpi ${col}" onclick="${fn}"><span>${icon(i,20)}</span><div><b>${n}</b><small>${label}</small></div></button>`).join('')}</div>
 <div class="overview"><div class="stack"><section class="card"><div class="heading row between"><h2>Prioritas Customer Care</h2><button class="link small" onclick="goTracker('Aktif')">Lihat semua ${icon('ArrowRight',15)}</button></div>
 ${active.slice(0,6).map(c=>`<button class="queueRow" onclick="selectThread('${c.t.id}',1)">
 <span><b>${esc(c.t.alias)}</b><small>${esc(c.topic)}</small></span><span>${pill(c.priority,tone(c.priority))}</span><span><b>${esc(c.stage)}</b><small>${channelName(c.t)}</small></span><span class="${c.late?'warning':''}">${hintText(c)}<small>${c.notice?stamp(c.notice):c.reference?stamp(c.reference):time(c.opened)}</small></span>${icon('ChevronRight',16)}</button>`).join('')||empty('Tidak ada kebutuhan aktif.')}</section>
 <section class="card channels"><h3>Percakapan per kanal</h3><div class="row wrap">${['Chat','Email','Telepon'].map(k=>`<button onclick="filter='Semua';search='';channel='${k}';nav(0)">${channelIcon({channel:k})} ${channelName({channel:k})} <b>${S.threads.filter(t=>t.channel===k).length}</b></button>`).join('')}</div></section></div>
 <aside class="stack"><section class="card pad stack"><div class="row between"><h2>Janji dan pengingat</h2>${pill(notices.length+' kebutuhan','blue')}</div>
 ${notices.map(c=>`<button class="pledge" onclick="selectThread('${c.t.id}',1)"><span class="row between"><b>${esc(c.t.alias)}</b>${pill(c.late?'Janji terlewati':c.notice||c.plan?'Janji CC':'Pengingat',c.late?'red':'blue')}</span><span>${esc(c.topic)}</span>${c.notice?`<small>Kabar · ${stamp(c.notice)}</small>`:c.plan?`<small>${esc(c.plan.text)}</small>`:''}${c.reference?`<small>Layanan · ${stamp(c.reference)}</small>`:''}</button>`).join('')||empty('Belum ada janji atau pengingat.')}</section>
 <section class="card pad stack"><h3>Perlu respons</h3>${reply.map(t=>`<button class="link row between" onclick="selectThread('${t.id}')">${esc(t.alias)}<small>${time(latest(t).at)} ${icon('ChevronRight',14)}</small></button>`).join('')||'<small>Tidak ada pesan yang memerlukan respons.</small>'}</section></aside></div>`
}

let range='Semua'
function insights(){
 const start=range==='Semua'?'':new Date(Date.parse(S.now+'Z')-(Number(range)-1)*86400000).toISOString().slice(0,10)
 const threads=S.threads.filter(t=>t.messages.some(m=>m.at.slice(0,10)>=start&&m.role==='pelanggan'))
 const rows=all().filter(c=>c.opened.slice(0,10)>=start&&!c.ignored)
 const parts=rows.filter(c=>c.label==='Suku cadang')
 const praise=threads.filter(t=>t.messages.some(m=>m.at.slice(0,10)>=start&&m.role==='pelanggan'&&/(pelayanan(nya)? ramah|servis(nya)? bagus|sangat puas|layanan(nya)? baik|sangat membantu)/i.test(m.text)))
 const counts=S.labels.map(k=>[k,rows.filter(c=>c.label===k)]).sort((a,b)=>b[1].length-a[1].length)
 const hints={'Suku cadang':'Siapkan jawaban untuk pertanyaan stok yang sering diterima CC.','Keluhan servis':'Hubungi kembali pelanggan yang keluhannya belum terjawab.','Dokumen':'Periksa apakah faktur sudah diterima pelanggan setelah servis.','Jadwal servis':'Pastikan pelanggan sudah menerima konfirmasi waktu kunjungan.','Garansi':'Periksa apakah pelanggan sudah mendapat penjelasan syarat garansi.'}
 const ms=S.metrics
 const timed=rows.flatMap(c=>c.commitments||[]).filter(p=>p.when&&p.status==='Kabar disampaikan')
 const fulfilled=timed.filter(p=>p.delay===0)
 const voices=threads.map(t=>({t,words:t.messages.filter(m=>m.role==='pelanggan'&&m.at.slice(0,10)>=start)}))
 const moods=['Positif','Netral','Negatif'].map(label=>[label,voices.filter(({t,words})=>(words.some(m=>m.id===t.workflow.sentiment_id)?t.workflow.sentiment:'Netral')===label)])

 $('#view').innerHTML=`<div class="stack"><div class="row between wrap"><div class="row wrap filters">${[['Semua','Semua tanggal'],['7','7 hari'],['1','Hari ini']].map(([k,v])=>`<button class="${range===k?'current':''}" onclick="range='${k}';insights()">${v}</button>`).join('')}</div>${download()}</div>
 <div class="grid two"><section class="card pad stack"><h2>Kebutuhan pelanggan</h2><p class="muted">${rows.length} kebutuhan terdeteksi · ${threads.length} percakapan dengan pesan pelanggan</p>
 ${counts.map(([k,items])=>`<button class="stat" ${items.length?'':'disabled'} onclick="drill('${k}')"><span class="row between">${k}<b>${items.length} · ${Math.round(items.length*100/(rows.length||1))}%</b></span><span class="track"><i style="width:${items.length*100/(rows.length||1)}%"></i></span></button>`).join('')}
 <small>Proporsi berdasarkan kebutuhan yang pertama terdeteksi dalam periode ini, termasuk yang sudah ditutup. Deteksi yang diabaikan dikeluarkan. Klik kategori untuk memeriksa sumber.</small></section>
 <section class="card pad stack"><h2>Hal yang perlu diperiksa</h2>${counts.filter(x=>x[1].length).slice(0,3).map(([k,x])=>`<button class="pledge" onclick="drill('${k}')"><b>${k} · ${x.length} kebutuhan</b><span>${hints[k]}</span></button>`).join('')||empty('Belum ada kebutuhan untuk periode ini.')}
 <div class="hint">Indikasi dari sampel simulasi. Validasi dengan catatan operasional sebelum mengambil keputusan.</div></section>
 <section class="card pad stack"><h2>Permintaan suku cadang</h2>${parts.map(c=>`<button class="link row between" onclick="selectThread('${c.t.id}',1)">${esc(c.topic)}<small>${esc(c.t.alias)} ${icon('ChevronRight',14)}</small></button>`).join('')||'<small>Belum ada.</small>'}<h3>Apresiasi layanan · ${praise.length} percakapan</h3>${praise.map(t=>`<button class="link row between" onclick="selectThread('${t.id}')">${esc(t.alias)} · ${t.vehicle.unit}${icon('ChevronRight',15)}</button>`).join('')}<small>Apresiasi dihitung dari frasa positif eksplisit. Satu percakapan bisa memuat apresiasi dan permintaan lain.</small></section>
 <section class="card pad stack"><h2>Komunikasi CC</h2><div class="row wrap filters">${moods.map(([label,arr])=>`<button ${arr.length?'':'disabled'} onclick="mood('${label}')">${label} · ${arr.length}</button>`).join('')}</div><small>Sentimen berdasarkan frasa terakhir yang terdeteksi pada pesan pelanggan. Netral mencakup pesan tanpa sinyal yang jelas.</small>
 <h3>Kabar tepat waktu · ${timed.length?fulfilled.length+' dari '+timed.length:'Belum ada sampel'}</h3>
 <small>Hanya janji dengan jam pasti dan bukti hasil yang terdeteksi pada kebutuhan di periode ini. Janji yang masih terbuka ditampilkan di Follow-up.</small>
 <details><summary>Penggunaan sesi</summary>${table(['Seluruh tanggal','Jumlah'],[['Kebutuhan dituntaskan',all().filter(c=>c.stage==='Selesai'&&!c.ignored).length],['Analisis API tersimpan',ms.live],['Kegagalan API',ms.errors],['Token dilaporkan',ms.tokens]])}<small>Pratinjau, rekaman, respons usang dan permintaan gagal tidak termasuk jumlah token. Ekspor CSV mencakup seluruh sesi.</small></details><details><summary>Data simulasi</summary><div class="row wrap">${S.files.map(f=>dl('/'+f,f)).join('')}</div></details></section></div></div>`
 window.mood=label=>modal('Sentimen · '+label,`<div class="stack">${moods.find(x=>x[0]===label)[1].map(({t})=>`<button class="pledge" onclick="dismiss();selectThread('${t.id}');if(T().workflow.sentiment_id)focusMessage(T().workflow.sentiment_id)">${esc(t.alias)} · ${t.vehicle.unit}</button>`).join('')}</div>`)
 window.drill=k=>modal(k,`<div class="stack">${rows.filter(c=>c.label===k).map(c=>`<button class="pledge" onclick="dismiss();selectThread('${c.t.id}',1)"><b>${esc(c.t.alias)} · ${c.t.vehicle.unit}</b><span>${esc(c.topic)} · ${esc(c.stage)}</span><small>${time(c.opened)} WIB</small></button>`).join('')}</div>`)
}
