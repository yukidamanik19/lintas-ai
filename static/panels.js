
function switchPane(n){pane=n;inspector()}
function inspector(){
 const t=T(),a=t.analysis,pending=running[tid]===t.version,queued=!!timers[tid],outdated=S.now.slice(0,10)!==a.at.slice(0,10)
 const count=openNeeds(t).length
 $('#copilot').innerHTML=`<div class="aHead"><div class="row between"><div class="row grow"><button class="goBack flat" aria-label="Kembali ke antrean" onclick="smallDetail=false;render()">${icon('ArrowLeft',16)}</button><span class="aiicon">${spark()}</span><h3>${esc(t.alias)}</h3></div><button class="flat small" title="Analisis ulang" aria-label="Analisis ulang" onclick="analyze()" ${pending?'disabled':''}>${icon('RefreshCcw',14)} ${pending?'Menganalisis…':'Analisis ulang'}</button></div>
 <div class="row between caseContext"><button class="link small" onclick="vehicle()">${icon('Truck',16)}${t.vehicle.unit} · ${t.vehicle.wo}</button><button class="link small" onclick="focusMessage('')">${channelIcon(t)} ${channelName(t)} ${icon('ChevronRight',13)}</button></div>
 <div class="row tabs">${['Analisis',`Kebutuhan (${count})`,'Aktivitas'].map((v,i)=>`<button onclick="switchPane(${i})" class="${i===pane?'selected':''}">${v}</button>`).join('')}</div></div>
 <div class="panel">${pane===0?`
 ${pending||queued?`<div role="status" class="working"><i></i>${pending?'Memeriksa konteks dan alat…':'Menggabungkan pesan · '+S.delay+' detik'}</div>`:''}
 <div class="row between wrap"><span class="source ${a.source}">${icon(a.source==='sample'?'Archive':a.source==='offline'?'Database':'Zap',13)} ${esc(source(a))}</span><button class="link small" onclick="memory()">${a.context_size} pesan ${icon('ChevronRight',13)}</button></div>
 ${chatStatus(t)}
 ${a.provisional&&!queued&&!pending?'<div class="hint amber">Klik Analisis ulang untuk menyelesaikan hasil sementara.</div>':''}
 ${a.error?`<div class="hint red">${esc(a.error)}. Periksa kembali secara manual.</div>`:''}
 ${outdated?'<div class="hint amber">Hari telah berganti. Periksa kembali informasi sebelum membalas.</div>':''}
 ${critical(t)?'<div class="hint red">Perhatian segera · Eskalasi keselamatan</div>':''}
 ${a.blocked?'<div class="hint red">Pelanggan meminta tidak dihubungi. Balasan diblokir.</div>':''}
 ${analysisCards(t)}
 <button class="trace readLink" onclick="focusMessage('')">${icon('FileText',15)}Lihat bukti · ${t.messages.length} pesan${icon('ChevronRight',15)}</button>
 <div class="group"><div class="row between"><div class="eyebrow">Ringkasan pesan</div><small>Sentimen · ${esc(t.workflow.sentiment)}</small></div><p>${esc(a.summary)}</p></div>
 <div class="group"><div class="row between"><div class="eyebrow">Referensi baca saja</div><button class="link small" onclick="toolbox()">Periksa data</button></div>${a.traces.map((x,i)=>`<button class="trace" onclick="toolView(${i})">${icon('Database',16)}${esc(names[x.name])}${x.data.qty!==undefined?` · ${x.data.qty} unit`:''}${icon('ChevronRight',15)}</button>`).join('')||'<small>Belum ada pemeriksaan data.</small>'}</div>
 ${a.reply&&!a.blocked?`<div class="group"><div class="eyebrow">Draf jawaban</div><p>${esc(a.reply)}</p><button class="wide" onclick="draft()" ${outdated||pending||queued||a.provisional?'disabled':''}>${icon('PencilLine',16)}Tinjau draf</button></div>`:''}`:
 pane===1?t.cases.filter(c=>!c.ignored).sort(rank).map(c=>needCard(c,true)).join('')||empty('Belum ada kebutuhan yang perlu dipantau.'):
 `<button onclick="past()" class="wide small">${icon('History',15)}Riwayat analisis</button>`+t.log.slice().reverse().map(l=>`<div class="event"><small>${time(l.at)}</small><p>${esc(l.what)}</p></div>`).join('')}</div>
 ${pane===0&&!t.workflow.respond&&!t.workflow.suggestion&&!a.blocked&&!critical(t)?'<div class="sticky quiet">'+icon('CheckCheck',16)+' Tidak ada pertanyaan baru</div>':''}
 ${pane===0&&t.workflow.suggestion&&!a.blocked?`<div class="sticky"><button class="wide draftBtn" onclick="draft(true)" ${pending||queued||a.provisional?'disabled':''}>${spark()} Draf follow-up ${icon('ArrowRight',16)}</button></div>`:''}
 ${pane===0&&a.reply&&!a.blocked?`<div class="sticky"><button class="wide draftBtn" onclick="draft()" ${outdated||pending||queued||a.provisional?'disabled':''}>${spark()} Saran balasan ${icon('ArrowRight',16)}</button></div>`:''}`
}
function draft(update=false){
 const t=T()
 modal(update?'Draf follow-up':'Saran balasan',`<div class="stack"><div class="hint">${esc(t.alias)} · ${t.vehicle.unit} · ${channelName(t)} simulasi</div>
 ${update?'<small>Contoh draf berdasarkan kebutuhan terbuka. Sesuaikan dengan hasil terbaru sebelum menyalin.</small>':''}<label>Periksa sebelum menyalin<textarea rows="6" id="copytext" maxlength="1400">${esc(update?t.workflow.suggestion:t.analysis.reply)}</textarea></label>
 <small>Pengiriman tetap dilakukan oleh petugas di kanal asal. Periksa fakta, jadwal, dan kecocokan unit.</small>
 <button class="primary" id="copy">${icon('Copy',16)} Salin draf</button></div>`)
 $('#copy').onclick=async()=>{
  if((await api('pulse')).revision!==S.revision){dismiss();await load();return toast('Data diperbarui. Tinjau lagi draf ini.',true)}
  const input=$('#copytext')
  input.select()
  try{await navigator.clipboard.writeText(input.value)}
  catch{if(!document.execCommand('copy'))return toast('Salin teks yang dipilih secara manual.',true)}
  dismiss();toast('Draf disalin. Tempel di kanal asal untuk ditinjau staf.')
 }
}
function memory(){
 let t=T(),a=t.analysis
 modal('Memori percakapan',`<div class="stack"><p class="hint">${t.vehicle.wo} · ${t.vehicle.unit} · ${t.messages.length} pesan<br>${a.context_size} pesan dipilih pada analisis terakhir · ${time(a.at)} WIB</p><h3>Ringkasan terakhir</h3><p>${esc(t.memory)}</p><h3>Kebutuhan aktif</h3>${openNeeds(t).map(c=>`<p>${esc(c.topic)} · ${esc(c.stage)} · ${promiseTime(c)}</p>`).join('')||'<small>Belum ada.</small>'}<small>Untuk API, konteks mencakup 24 pesan terakhir, maksimal 8 pesan lama terkait, ringkasan, data kendaraan dan kebutuhan pelanggan. Pesan lain tetap di SQLite.</small><button onclick="past()">Riwayat analisis</button></div>`)
}
async function past(){
 const a=await api('history?'+new URLSearchParams(ref(T())))
 modal('Riwayat analisis',a.map(x=>`<div class="hint"><b>${esc(source(x))} · ${time(x.at)}</b><p>${esc(x.summary)}</p><small>${x.context_size} pesan · ${x.usage.input_tokens||0} token input · ${x.usage.output_tokens||0} token output</small></div><br>`).join('')||empty('Jalankan Analisis ulang untuk menyimpan hasil baru.'))
}
function vehicle(){
 const t=T(),v=t.vehicle
 modal('Riwayat '+v.unit,`<div class="stack"><img src="fleet.svg" width="150" alt=""><h3>HINO ${v.model} · ${v.tahun}</h3><p>${esc(t.alias)} · ${v.cabang}</p>${table(['WO','Selesai','Pekerjaan','Km'],t.history.slice().reverse().map(r=>[r.wo,fmt(r.selesai),r.pekerjaan,r.odometer_km]))}<button onclick="toolbox()">Lihat referensi simulasi</button></div>`)
}
function traceView(k,d){
 if(k==='check_sparepart_stock')return `<div class="hint"><b>${esc(d.komponen||'Komponen')} · ${esc(d.status)}</b>${d.kode?`<h2>${d.qty} unit</h2>${esc(d.kode)} / ${esc(d.cabang)} · ${esc(d.model)}<br>${esc(d.per)}`:''}</div><small>Data fiktif per cabang dan model. Minta verifikasi part number dan kecocokan unit kepada petugas.</small>`
 if(k==='get_available_service_slots')return `<div class="hint">${d.opsi_wib.map(x=>esc(x)+' WIB').join('<br>')}<br>${esc(d.status)}</div>`
 if(k==='get_service_history')return table(['WO','Tanggal','Pekerjaan'],d.riwayat.map(r=>[esc(r.wo),fmt(r.selesai),esc(r.pekerjaan)]))
 return d.dokumen.map(r=>`<div class="hint"><b>${esc(r.id)} · rev ${esc(r.revisi)}</b><p>${esc(r.text)}</p></div>`).join('')||empty('Tidak ada kutipan yang sesuai.')
}
function toolView(i){
 const x=T().analysis.traces[i]
 modal(names[x.name],`<div class="stack"><small>${esc(x.name)} · ${esc(source(T().analysis))}</small>${traceView(x.name,x.data)}<button onclick="toolbox()">Periksa data lain</button></div>`)
}
function toolbox(){
 modal('Lihat referensi simulasi',`<form id="tools" class="stack"><label>Sumber<select id="tool">${opts(names)}</select></label>
 <label id="part">Komponen<select id="sku">${opts(['kampas rem','filter oli','filter solar','kampas kopling','filter udara','aki','v-belt'])}</select></label><label id="asking" hidden>Kata kunci panduan sintetis<input id="query" placeholder="Misalnya garansi"></label><button class="primary">Periksa</button><div id="toolResult" class="stack"></div></form>`)
 $('#tool').onchange=()=>{$('#part').hidden=$('#tool').value!=='check_sparepart_stock';$('#asking').hidden=$('#tool').value!=='search_service_guide';$('#toolResult').innerHTML=''}
 $('#tools').onsubmit=async e=>{e.preventDefault();let k=$('#tool').value;let result=await api('lookup',{...ref(T()),tool:k,part:$('#sku').value,query:$('#query').value});$('#toolResult').innerHTML=traceView(k,result)}
}

load(true).then(()=>watchChanges(()=>S.revision,()=>load(false)))
