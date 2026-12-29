function flows(t){
 return [...t.cases,...t.analysis.proposals.filter(p=>!p.case_id)].map(p=>p.flow).filter(Boolean)
}
function eventCaption(t,id){
 const e=flows(t).flatMap(f=>f.events).find(e=>e.mid===id)
 if(!e||e.kind==='request')return ''
 const linked=t.cases.flatMap(c=>c.commitments||[]).filter(p=>p.mid===id)
 if(linked.length&&linked.every(p=>p.status!=='Aktif'))return e.title+' · '+[...new Set(linked.map(p=>p.status))].join(' / ')
 if(e.replaced_by)return 'Riwayat · '+e.title.toLowerCase()
 if(e.kind==='schedule'&&e.when)return 'Waktu layanan · '+time(e.when)
 return e.title
}
function chatStatus(t){
 const w=t.workflow
 return `<div class="row between wrap conversationStatus">${pill(w.chat,tone(w.chat))}<button class="link small" onclick="showStatusHistory()">${icon('History',13)} Riwayat</button></div>
 ${w.unlinked.length?`<div class="hint amber">Pastikan permintaan yang dimaksud dalam pesan ${esc(w.unlinked.join(', '))}.</div>`:''}`
}
function showStatusHistory(){
 const t=T(),rows=flows(t).flatMap(x=>x.events)
 const evs=t.messages.map(m=>[m,rows.find(e=>e.mid===m.id)]).filter(([m,e])=>e||m===latest(t))
 modal('Riwayat status',`<div class="stack"><div class="hint">${esc(t.alias)} · ${t.vehicle.wo}<br>${esc(t.workflow.chat)}</div>`+evs.reverse().map(([m,e])=>`<button class="trail" onclick="dismiss();focusMessage('${m.id}')"><small>${m.id} · ${time(m.at)} · ${m.role==='staf'?'Staf':'Pelanggan'}</small><b>${esc(eventCaption(t,m.id)||e?.title||t.workflow.chat)}</b><span>${esc(m.text)}</span>${e?.answered_by||e?.replaced_by?`<small>Diperbarui melalui ${e.answered_by||e.replaced_by}</small>`:''}</button>`).join('')+'</div>')
}
