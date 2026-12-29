"""Create a repeatable synthetic fleet, linked work orders, notes and classifier."""
import random, csv, json, datetime as dt, math,re
from collections import Counter
from pathlib import Path
D=Path('data')
LABELS=['Suku cadang','Keluhan servis','Dokumen','Jadwal servis','Apresiasi','Klarifikasi']
PICS=['Tim Sparepart','Service Advisor','Admin Servis','Customer Care','Kepala Bengkel']
CHANNEL=['Telepon','Pesan teks','Email','Tatap muka']
EXAMPLE='Servis kemarin sudah selesai, tetapi saya masih menunggu informasi kampas rem yang dijanjikan besok pagi. Truk tersebut akan digunakan untuk pengiriman hari Jumat.'
# Last two phrasings per class are reserved for evaluation.
PHRASES=[
['Mohon cek ketersediaan {p} untuk unit kami','Masih menunggu kabar stok {p}, tolong hubungi lagi','Tolong berikan harga dan estimasi kedatangan {p}','Apakah {p} sudah tersedia di cabang?','Berapa biaya ganti {p}? Belum dapat penawaran','Minta konfirmasi pengiriman sparepart {p}','Menunggu informasi {p} yang dijanjikan oleh petugas','Kapan pesanan {p} bisa diambil di toko?','Suku cadang {p} katanya kosong, kapan masuk?'],
['Setelah servis {b} masih terjadi','Hasil perbaikan kurang baik, {b} kembali terasa','Keluhan belum selesai, {b} sejak dari bengkel','Unit sudah keluar bengkel tapi {b}','Pelanggan kecewa karena {b} muncul lagi','Tolong periksa ulang karena {b}','Sesudah diservis malah {b}, minta ditangani','Kenapa {b} dua hari setelah perbaikan?','Truk baru dari bengkel dan sekarang {b}'],
['Tolong kirim ulang invoice servis','Minta salinan faktur pajak','Bukti pembayaran belum saya terima','Mohon rincian biaya pada tagihan','Nota servis masih salah tulis nama','Kuitansi servis mohon diperbaiki','Mohon email dokumen invoice','Bisa dibantu cari nota pembayaran?','Rincian faktur yang masuk kurang lengkap'],
['Minta booking servis berkala','Tolong ubah jadwal perawatan','Apakah ada slot untuk servis berikutnya?','Ingin buat janji masuk bengkel','Mohon penjadwalan ulang servis rutin','Kapan bisa reservasi untuk ganti oli?','Minta jadwal kunjungan servis berikutnya','Bisa geser booking ke minggu depan?','Ada waktu kosong untuk perawatan berkala?'],
['Servis memuaskan dan unit sudah normal','Terima kasih atas pelayanannya, tidak ada keluhan','Petugas sangat membantu, semua sudah beres','Semua baik, tidak perlu dihubungi kembali','Puas dengan hasil servis, terima kasih','Pelayanan ramah dan cepat, kendaraan lancar','Tidak ada masalah setelah servis, sudah lancar','Mekanik ramah, truk kembali normal','Sangat puas, terima kasih semuanya'],
['Mohon hubungi saya','Ada yang mau ditanyakan','Saya tunggu kabarnya','Tolong dicek lagi ya','Kurang jelas informasinya','Nanti saja saya jelaskan','Masih ada urusan yang kemarin','Bisa dibantu sebentar?','Bagaimana yang waktu itu?']]
PARTS=['kampas rem','filter oli','filter solar','kampas kopling','filter udara','aki','v-belt']
BUGS=['rem blong','mesin berisik','lampu indikator menyala','oli bocor','setir bergetar','mesin sulit hidup','rem tidak berfungsi']
def features(text):
    tokens=re.findall(r'[a-z0-9]+',text.lower())
    f=Counter()
    for w in tokens:
        f[w]+=2
        s='^'+w+'$'
        for i in range(len(s)-2):f['#'+s[i:i+3]]+=1
    return f
def unit(v):
    length=math.sqrt(sum(a*a for a in v.values())) or 1
    return {k:x/length for k,x in v.items()}
def vector(text,idf):
    return unit({k:(1+math.log(n))*idf[k] for k,n in features(text).items() if k in idf})
def fit(rows):
    docs=[r for r in rows if r['split']=='latih']
    freq=Counter(k for r in docs for k in features(r['catatan']))
    idf={k:1+math.log((len(docs)+1)/(n+1)) for k,n in freq.items()}
    centers=[]
    for l in LABELS:
        total=Counter()
        for r in docs:
            if r['label']==l:total.update(vector(r['catatan'],idf))
        centers.append(unit(total))
    return {'idf':idf,'centers':centers}
def classify(note,m):
    v=vector(note,m['idf'])
    scores=sorted(((sum(x*c.get(k,0) for k,x in v.items()),i) for i,c in enumerate(m['centers'])),reverse=True)
    (s,i),(t,_)=scores[:2]
    return (i if s>=.145 and s-t>=.038 else 5),round(s,3),round(s-t,3)
def save(file,rows):
    with (D/file).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def generate():
    D.mkdir(exist_ok=True)
    rng=random.Random(311)
    pick=rng.choice
    fleet=[dict(unit=f'UNIT-{i:03}',akun=f'Armada {rng.randrange(1,48):02}',model=pick(['300 · 136 HDL','300 · 115 SD STD','500 · FG 260 JK','500 · FL 260 JW','500 · FM 280 JW']),tahun=rng.randint(2020,2025)) for i in range(1,221)]
    save('armada.csv',fleet)
    km={a['unit']:rng.randint(10,250)*1000 for a in fleet}
    orders=[];notes=[]
    for i in range(1260):
        day=dt.date(2026,1,1)+dt.timedelta(days=i*353//1260)
        a=fleet[i%len(fleet)]
        key=a['unit'];km[key]+=rng.randint(2,13)*1000
        orders.append(dict(wo=f'WO-{260001+i}',unit=key,cabang=pick(['Kertapati','Tanjung Api-Api']),tanggal=str(day),selesai=str(day+dt.timedelta(days=int(i==1259))),odometer_km=km[key],pekerjaan=pick(['Servis berkala','Pemeriksaan rem','Ganti oli dan filter','Pemeriksaan kelistrikan','Pemeriksaan kopling']),biaya_idr=rng.randint(6,115)*50000))
        j=i%6
        test=i>=1008
        phrase=pick(PHRASES[j][-2:] if test else PHRASES[j][:-2]).format(p=pick(PARTS),b=pick(BUGS))
        note=pick(['','Pak, ','Dari pelanggan: ','Info armada, ','Bu, '])+phrase+pick(['.','.', ' ya.',' untuk unit ini.'])
        if j<4:note+=pick(['',' Ditunggu besok pagi.',' Mohon kabari hari ini.',' Unit dibutuhkan untuk pengiriman.',' Truk akan berangkat Jumat.'])
        notes.append(dict(id=f'CC-{i+1:04}',wo=orders[-1]['wo'],waktu=str(day+dt.timedelta(days=1))+f' {rng.randint(8,16):02}:{rng.randint(0,59):02}',kanal=pick(CHANNEL),catatan=note,label=LABELS[j],split='uji' if test else 'latih'))
    notes[-1]['waktu']='2026-12-20 16:30'
    save('perintah_kerja.csv',orders);save('interaksi.csv',notes)
    train(notes)
def train(notes=None):
    if notes is None:
        with (D/'interaksi.csv').open(encoding='utf-8-sig') as f:notes=list(csv.DictReader(f))
    m=fit(notes)
    matrix=[[0]*6 for _ in LABELS]
    for r in notes:
        if r['split']=='uji':matrix[LABELS.index(r['label'])][classify(r['catatan'],m)[0]]+=1
    m['matrix']=matrix;m['train']=sum(r['split']=='latih' for r in notes);m['test']=sum(map(sum,matrix))
    m['accuracy']=round(100*sum(row[i] for i,row in enumerate(matrix))/m['test'],1)
    (D/'model.json').write_text(json.dumps(m))
    print('Akurasi simulasi',m['accuracy'],matrix,classify(EXAMPLE,m))
if __name__=='__main__':generate()
