
const frames=[['simulator','Kanal pelanggan','MessagesSquare'],['dashboard','Customer Care','ChartColumn']]
$('#app').innerHTML=`<div class="demoBar row between"><div class="row"><img src="favicon.svg" alt="" width="32"><b>Lintas AI</b><span class="divider">Demo lokal</span></div>
 <div class="row demoSteps"><span>01 &nbsp; Komunikasi</span>${icon('ArrowRight',15)}<span>02 &nbsp; Analisis AI</span>${icon('ArrowRight',15)}<span>03 &nbsp; Follow-up</span></div>
 <div class="row"><span class="badge">Data latihan</span><button onclick="guide()">${icon('BookOpen',15)} Panduan</button><button aria-label="Ulangi latihan" onclick="resetDemo()">${icon('RotateCcw',15)} Ulangi</button></div></div>
 <div class="deviceTabs row"><button onclick="choose(0)">Kanal pelanggan</button><button onclick="choose(1)">Dashboard AI</button></div>
 <div class="wall" data-side="0">${frames.map(([url,title,i])=>`<section><div class="cap row between"><b class="row">${icon(i,16)}${title}</b><a target="_blank" rel="noopener" title="Buka di tab terpisah" href="${routeTo('/'+url)}">${icon('ArrowUpRight',16)}</a></div><iframe title="${title}" id="${url}" src="${routeTo('/'+url)}"></iframe></section>`).join('')}</div>`
function choose(i){
 $('.wall').dataset.side=i
 document.querySelectorAll('.deviceTabs button').forEach((b,n)=>b.classList.toggle('primary',i===n))
}
choose(0)
window.addEventListener('message',e=>{
 if(e.origin!==location.origin||!/^C\d+$/.test(e.data?.id))return
 const sim=$('#simulator').contentWindow,dash=$('#dashboard').contentWindow
 if(e.source===sim&&e.data.kind==='showCase')dash.postMessage(e.data,location.origin)
 if(e.source===dash&&e.data.kind==='showChannel')sim.postMessage(e.data,location.origin)
})
function guide(){
 modal('Alur demo 90 detik',`<div class="stack"><p class="hint">Kiri menunjukkan contoh kanal komunikasi yang digunakan staf. Kanan menunjukkan sistem internal yang memantau percakapan. Kedua sisi memakai data fiktif.</p>
 <p><b>1 · Staf menerima pertanyaan</b><br>Di Lintang Logistik UNIT-160, klik Contoh berikutnya lalu kirim. Pertanyaan stok muncul di Perlu respons.</p>
 <p><b>2 · CC menjanjikan kabar</b><br>Kirim dua contoh berikutnya. Sesudah CC menyampaikan rencana dan pelanggan berterima kasih, kebutuhan tetap terbuka.</p>
 <p><b>3 · Waktu layanan menjadi pengingat</b><br>Klik +24 jam. Pukul 08.00 adalah waktu pengecekan. CC perlu mencari kabar. Bandingkan dengan Musi Trans yang punya janji memberi kabar pukul 14.00.</p>
 <p><b>4 · Pastikan pelanggan menerima jawaban</b><br>Kirim contoh hasil dari CC. Tinjau buktinya, klik Tandai selesai dan konfirmasikan hasil. Periksa Ringkasan serta Wawasan.</p>
 <p><b>Pak Jaya</b><br>Pilih Sagara Distribusi. Dua kebutuhan tetap terpisah dan satu draf bisa menjawab keduanya.</p><small>Ulangi memulihkan sesi latihan saja. Mode offline aktif saat server latihan dimulai. Mode API memerlukan akses OpenAI dan menggunakan token berbayar.</small><button class="primary" onclick="dismiss()">Mulai demo</button></div>`)
}
