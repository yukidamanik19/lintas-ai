"""Replay evidence in message order. Operational records and conversation turns are independent."""
import datetime as dt
import re

def has(pattern,text):
    return bool(re.search(pattern,text,re.I))

ACK=r'(?:(?:baik(?:lah)?|ok(?:e|ay)?|si[ay]p|sip|ya|iya|setuju|boleh|sudah diterima|diterima|terima\s*kasih|makasih|thanks?|noted|saya (?:tunggu(?: kabarnya)?|mengerti|paham)|ditunggu(?: kabarnya)?|pak|mas|mbak|kak|bu|bang|gan|min|bos|admin|dok|bapak|ibu|kami tunggu|sudah jelas|mantap)\b[\s,.!🙏👍✅]*)+'
DAY=r'\b(hari ini|besok|esok|lusa|senin|selasa|rabu|kamis|jum[’\x27]?at|sabtu|minggu)\b'
MONTHS='januari februari maret april mei juni juli agustus september oktober november desember'.split()
CLOCK=r'\b(?:(?:pukul|jam|pkl\.?)\s*(\d{1,2})(?:[:.](\d{2}))?|(\d{1,2})[:.](\d{2}))\b'
NAMES={'notify':'Janji memberi kabar','plan':'Tindakan dijanjikan','schedule':'Waktu layanan disebutkan','waiting':'Menunggu pelanggan',
       'update':'Kabar disampaikan','work':'Informasi proses diterima','complete':'Hasil dilaporkan','cancel':'Pembatalan',
       'change':'Permintaan perubahan','reopen':'Keluhan berlanjut','ack':'Tanggapan pelanggan','request':'Perlu balasan'}
SIGNALS=list(NAMES)
def timing(text,stamp):
    """Resolve relative Indonesian time against the source message, never today's clock."""
    s=text.lower()
    if has(r'di(?:ubah|geser|undur|maju|jadwalkan ulang)|ganti|reschedule|pindah',s):
        s=re.split(r'\b(?:ke|jadi|menjadi)\s+',s)[-1]
    base=dt.date.fromisoformat(stamp[:10])
    day=None
    named=re.search(DAY,s)
    month=re.search(r'\b(\d{1,2})\s+('+'|'.join(x[:3]+r'(?:'+x[3:]+r')?' for x in MONTHS)+r')\b(?:\s+(\d{4}))?',s)
    numeric=re.search(r'\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b',s)
    if month or numeric:
        m=month or numeric
        num=next(i+1 for i,x in enumerate(MONTHS) if x.startswith(m[2])) if month else int(m[2])
        try:day=dt.date(int(m[3] or base.year),num,int(m[1]))
        except ValueError:return '',''
    elif named:
        n=re.sub(r'[’\x27]','',named[1])
        diff={'hari ini':0,'besok':1,'esok':1,'lusa':2}.get(n)
        if diff is None:
            diff=('senin selasa rabu kamis jumat sabtu minggu'.split().index(n)-base.weekday())%7
            if 'depan' in s and diff==0:diff=7
        day=base+dt.timedelta(days=diff)
    clocks=list(re.finditer(CLOCK,s))
    if not day or len(clocks)!=1:return str(day or ''),''
    m=clocks[0];hour=int(m[1] or m[3]);minute=int(m[2] or m[4] or 0)
    if hour>23 or minute>59 or has(r'\b(?:atau|antara|sekitar|kira.kira)\b',s):return str(day),''
    if 1<=hour<12 and has(r'\b(?:siang|sore|malam)\b',s):hour+=12
    if hour==12 and 'malam' in s:hour=0
    return str(day),f'{day}T{hour:02d}:{minute:02d}'

def classify(m,hint=''):
    s=m['text'].lower().strip()
    date,when=timing(s,m['at'])
    customer=m['role']=='pelanggan'
    question='?' in s or has(r'\b(apakah|kapan|berapa|bagaimana|gimana|bisa kah|tolong|minta)\b',s)
    negative=has(r'\b(belum|tidak|nggak|gak|belom|ga|bukan|jangan|masih menunggu)\b',s)
    cancel=has(r'\b(batal(?:kan)?|dibatalkan|membatalkan|cancel|tidak jadi|ga jadi|gak jadi)\b',s) and not has(r'jangan (?:di)?batal|tidak (?:di)?batal|belum (?:di)?batal',s)
    change=has(r'\b(ubah|diubah|geser|digeser|undur|diundur|pindah|dipindah|ganti jadwal|jadwal ulang|reschedule|dijadwalkan ulang|maju(?:kan)?)\b',s)
    done=has(r'\b(selesai|beres|teratasi|terkirim|sudah diterima|sudah normal|sudah masuk|sudah sampai|sudah diperbaiki|sudah ditangani|sudah dicek|telah dicek|sudah dipasang|sudah dikirim|sudah diverifikasi|sudah kami (?:kirim|cek|periksa|pasang|proses)|telah kami (?:kirim|periksa|cek)|sudah kami konfirmasi)\b',s)
    if customer:
        if cancel:return 'cancel'
        if change or hint=='change':return 'change'
        if has(r'masih (?:berisik|rusak|bocor|bergetar|bermasalah|sama|belum)|belum (?:beres|selesai|diterima|masuk|teratasi)|kambuh|bermasalah lagi|rusak lagi',s):return 'reopen'
        if not question and not negative and has(r'\b(?:baik|siap|oke|setuju|ya)[, ]+(?:saya|kami) (?:akan )?(?:datang|hadir|ke sana|kesana|ke bengkel)\b',s):return 'ack'
        if re.fullmatch(ACK,s):return 'ack'
        if question or negative:return 'request'
        if done or hint=='complete':return 'complete'
        return 'ack' if hint=='ack' else 'request'
    if has(r'(?:belum|tidak|jangan) (?:jadi |pernah )?(?:di)?batal',s):return ''
    if cancel and not question and not (change and date):return 'cancel'
    if question or has(r'\b(?:mohon|tolong|silakan|boleh)\s+(?:bantu |di)?(?:konfirmasi|kirim|berikan|jelaskan|lengkapi|sebutkan|informasikan|pilih)|menunggu (?:konfirmasi|jawaban) (?:bapak|ibu|anda|pelanggan)',s):return 'waiting'
    if has(r'belum (?:ada |bisa |dapat )?(?:jadwal|dipastikan|dikonfirmasi|ditentukan)|belum (?:pasti|fix)|tidak jadi|mungkin|jika |kalau |opsi |usul|rencana(?:nya)? ',s):return 'update'
    if has(r'\b(?:stok|barang|suku cadang).{0,42}\b(?:tersedia|kosong|habis|sudah ada)\b',s) and not negative and not has(r'akan|apabila|seandainya',s):return 'complete'
    if done and not negative and not has(r'\b(?:akan selesai|diperkirakan selesai|estimasi selesai|target selesai|setelah selesai|bila selesai)\b',s):return 'complete'
    if has(r'sedang (?:berlangsung|berjalan|dikerjakan|dilakukan)|sedang (?:kami |dalam )?(?:di)?(?:proses|cek|periksa|kerja|perbaiki|pemeriksaan|pengerjaan)|dalam pengerjaan',s):return 'work'
    callback=has(r'(?:akan |kami |saya |pasti |segera |nanti ).{0,30}(?:kabar(?:i|kan)?|beri (?:info|kabar)|menghubungi|hubungi|menginformasi|infokan|mengonfirmasi|konfirmasi kembali|update)',s)
    job=has(r'jadwal|dilakukan|dilaksanakan|pemeriksaan|pengecekan|diperiksa|pemasangan|pengiriman|diantar|dipasang|dikirim|booking|reservasi|datang|servis|kami (?:cek|periksa|kirim|pasang)|akan (?:cek|kirim|periksa)|slot',s)
    if date and (change or job or hint=='schedule' or (not callback and when and has(r'^(?:baik[, ]*|oke[, ]*)?(?:besok|lusa|hari ini|jam|pukul)',s))) and not negative and not (callback and not change and not has(r'dijadwalkan|akan dilakukan|jadwalnya|penjadwalan',s)):return 'schedule'
    if change and not date and not negative:return 'change'
    if callback and not negative and not has(r'(?:sudah|telah) (?:mendapat|menerima|memberi|dapat)',s):return 'notify'
    if has(r'\b(?:akan|kami|saya|siap)\b.{0,50}(?:cek|periksa|koordinasi|kirim|teruskan|proses|tangani|tindak lanjuti)',s) and not negative:return 'plan'
    if negative:return 'update'
    if hint in ('notify','plan','work','complete','waiting','update','cancel'):return hint
    return 'update' if has(r'(?:hasil|stok|jadwal|kabar|informasi|terkonfirmasi|tersedia|sudah)',s) else ''

def key(item,ai):
    return (item['label'],ai.part_name(item['topic']) if item['label']==ai.LABELS[0] else '')

def choose(m,items,ai,hint):
    """Do not apply an ambiguous message across several jobs."""
    text=m['text'].lower()
    exact=[k for k,c in items.items() if c.get('id','').lower() and c['id'].lower() in text]
    if exact:return exact
    tags=[ai.LABELS[i] for i in ai.tags(text) if i!=4]
    sub=[k for k in items if k[0] in tags]
    part=ai.part_name(text)
    match=[k for k in sub if part and k[1]==part]
    if match and len(tags)==1:return match
    if len(sub)==1:return sub
    if len(items)>1 and has(r'\b(?:keduanya|kedua permintaan|semua permintaan)\b',text):return list(items)
    if len(sub)>1 and has(r'\b(keduanya|kedua|semua)\b',text):return sub
    if len(items)==1:
        k=next(iter(items))
        if part and k[1] and part!=k[1]:return []
        if tags and not sub and any(x in tags for x in ['Dokumen','Garansi','Suku cadang']):return []
        return [k]
    if hint and tags:
        likely=[k for k in (sub or items) if k[0]==hint['label']]
        if len(likely)==1 and not (part and likely[0][1] and part!=likely[0][1]):return likely
    return []
