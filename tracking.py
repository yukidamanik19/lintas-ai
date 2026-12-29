"""Follow-up register. Evidence of a need does not imply that another team was notified."""
import re,datetime as dt
import lifecycle as life
import copilot as ai

CATEGORIES=[ai.LABELS[i] for i in (0,1,2,3,6)]
REPLY='Perlu respons'
FOLLOW='Perlu tindak lanjut'
WAIT='Menunggu pelanggan'
DONE='Selesai'
STAGES=[REPLY,FOLLOW,WAIT,DONE]
def num(mid):return int(mid[1:])
def note(t,at,text):t['log'].append(dict(at=at,what=text))

def needs(t):return [c for c in t['cases'] if not c['closed']]
def key(c):return life.key(c,ai)
def create(t,p,m):
    label=p['label']
    title=p['topic']
    if label=='Dokumen' and life.has('invoice|faktur',m['text']):title='Salinan invoice' if 'invoice' in m['text'].lower() else 'Pengiriman ulang faktur'
    n=max([int(c['id'].split('-')[-1]) for c in t['cases']]+[0])+1
    c=dict(id=t['id']+'-'+str(n).zfill(2),label=label,topic=title,priority=p['priority'],
        opened=m['at'],start=num(m['id']),action=p['action'],evidence=[m['id']],closed='',result='',
        stage=REPLY,due='',events=[],corrected=False)
    t['cases'].append(c)
    note(t,m['at'],c['id']+' · Terdeteksi otomatis · '+title+' · '+m['id'])
    return c

def booking_request(t,m):
    if m['role']!='pelanggan' or not life.has(r'jam berapa|pukul berapa|kapan|mau datang|akan datang',m['text']):return False
    prior=t['messages'][:num(m['id'])-1]
    prev=next((x for x in reversed(prior[-3:]) if x['role']=='staf'),None)
    return bool(prev and prev['at'][:10]==m['at'][:10] and life.has(r'penggantian|pergantian|pemasangan|silakan datang|bisa datang|slot servis',prev['text']) and not life.has(r'belum|tidak|mungkin|\?',prev['text']))

def anchor_time(t,no,m,e,known):
    """A short staff reply can complete an earlier date in the same exchange."""
    text=m['text']
    if m['role']!='staf' or e['date'] or not life.has(life.CLOCK,text):return []
    if e['kind'] in ('waiting','cancel','change','complete') or life.has(r'belum|tidak|mungkin|jika|kalau|opsi|usul|[?]',text):return []
    visit=life.has(r'datang|pemasangan|penggantian|pergantian|slot|kunjungan',text)
    if not visit and not life.has(r'^(?:baik[, ]*)?(?:jam|pukul|pkl)|dijadwalkan|dilakukan',text):return []
    recent=t['messages'][max(0,no-5):no-1]
    anchor=next((x for x in reversed(recent) if x['role']=='staf'),None)
    if not anchor or anchor['at'][:10]!=m['at'][:10]:return []
    if life.has(r'belum|tidak|mungkin|jika|kalau|atau|antara|[?]',anchor['text']):return []
    day,exact=life.timing(anchor['text'],anchor['at'])
    if not day or exact or not life.has(r'jadwal|datang|pergantian|penggantian|pemasangan|slot|dilakukan|pemeriksaan|pengecekan|diperiksa',anchor['text']):return []
    if any(life.timing(x['text'],x['at'])[0] or life.classify(x) in ('change','cancel') for x in recent if num(x['id'])>num(anchor['id'])):return []
    if life.has('datang|pergantian|penggantian|pemasangan|slot',anchor['text']):visit=True
    eligible=[k for k in known if k[0]=='Jadwal servis'] if visit else life.choose(anchor,known,ai,None)
    if len(eligible)!=1:return []
    _,when=life.timing('hari ini '+text,day+'T00:00')
    if not when:return []
    e.update(kind='schedule',title=life.NAMES['schedule'],date=day,when=when,anchor=anchor['id'])
    return eligible

def register(t):
    a=t['analysis'];messages=t['messages']
    latest=messages[-1]
    offers=[m for m in messages if booking_request(t,m)]
    if offers and not any(p['label']=='Jadwal servis' for p in a['proposals']) and not a['critical'] and not a['blocked']:
        a['proposals'].append(dict(label='Jadwal servis',topic='Jadwal kunjungan bengkel',case_id='',priority='Normal',evidence=[offers[-1]['id']],action='Periksa waktu kedatangan dengan Service Advisor.'))
    # Only a customer request can open a row. Reanalysis does not generate new work.
    for p in a['proposals']:
        label=p['label']
        if label not in CATEGORIES:continue
        candidates=[c for c in needs(t) if key(c)==key(p) or c['id']==p.get('case_id')]
        if label=='Suku cadang' and not key(p)[1] and len([c for c in needs(t) if c['label']==label])>1:continue
        c=candidates[0] if len(candidates)==1 else None
        if not c:
            past=max([x.get('through',0) for x in t['cases'] if x['closed'] and key(x)==key(p)]+[0])
            sources=[m for m in messages if m['role']=='pelanggan' and m['id'] in p['evidence'] and num(m['id'])>past and life.classify(m) not in ('ack','complete','cancel','change') and not ai.OPTOUT.search(m['text'])]
            if not sources:continue
            tagged=[m for m in sources if ai.LABELS.index(label) in ai.tags(m['text']) or (label=='Jadwal servis' and m in offers)]
            if not tagged and not a['critical'] and (past or (needs(t) and a['source']=='offline')):continue
            if not tagged and not a['critical'] and len(needs(t))>1 and not ai.tags(latest['text']):continue
            m=(tagged or sources)[0]
            if label=='Jadwal servis' and needs(t) and life.has('jadwal',m['text']):
                new_booking=life.has(r'pasang|reservasi|booking|servis berikut|servis rutin|ambil slot|servis baru',m['text'])
                related=life.has(r'ubah|geser|batal|yang tadi|kabar|bagaimana jadwal|pengecekan|pemeriksaan|cek stok|jadwalnya',m['text'])
                if not new_booking and (related or any(x.get('flow',{}).get('agenda') for x in needs(t))):continue
            c=create(t,p,m)
        if p['priority']=='Kritis':
            c.update(priority='Kritis')
        elif p['priority']=='Tinggi' and not c.get('corrected') and c['priority']!='Kritis':
            c['priority']='Tinggi'
        p.update(case_id=c['id'],processed=True)
    sync(t)

def coordinated(s):
    return not life.has(r'belum|tidak|akan segera|jika|apakah|pelanggan|pemilik|pengemudi|\?',s) and life.has(r'admin|tim|bengkel|gudang|advisor|teknisi|mekanik|sparepart|suku cadang|koordinasi',s) and life.has(r'(?:sudah|telah).{0,32}(?:hubungi|menghubungi|koordinasi|teruskan|diteruskan|sampaikan ke|mengontak|diinformasikan ke)',s)

def event(m,hint):
    text=m['text']
    kind=life.classify(m,hint)
    if m['role']=='staf':
        if life.has(r'masih menunggu|belum ada hasil|belum ada konfirmasi',text) and not life.has(r'\?',text):kind='update'
        elif life.has(r'kampas|filter |spare\s?part|suku cadang|stok|\baki\b|v-belt|onderdil',text) and life.has(r'\btersedia\b',text) and not life.has(r'belum|tidak|jika|akan tersedia|[?]',text):kind='complete'
        elif coordinated(text) and kind not in ('complete','schedule'):kind='coordinated'
        elif life.has(r'(?:akan|nanti).{0,28}(?:menghubungi|hubungi|koordinasi|teruskan).{0,32}(?:admin|tim|bengkel|gudang|advisor)',text) and not life.has(r'kabar|update|info kembali',text):kind='contact'
        elif kind=='schedule' and life.has(r'akan (?:kami )?(?:kabari|mengabari|memberi kabar)',text) and not life.has('dijadwalkan|dilakukan',text):kind='notify'
    date,when=life.timing(text,m['at'])
    title={'coordinated':'Koordinasi dilaporkan','contact':'Janji menghubungi tim'}.get(kind,life.NAMES.get(kind,'Pembaruan'))
    return dict(text=text,mid=m['id'],kind=kind,at=m['at'],date=date,when=when,role=m['role'],title=title,critical=bool(ai.CRITICAL.search(text)))


def migrate(t):
    """Keep messages, decisions and evidence. Retire old department settings."""
    t['schema']=6
    t['log']=[x for x in t['log'] if not life.has(r' · Disetujui · |Tunggu tim|Tenggat pemantauan|target pemantauan|Batas pemantauan|penugasan',x['what'])]
    note(t,t['messages'][-1]['at'],'Riwayat diimpor dari v5. Status CC dihitung kembali dari pesan.')
    for p in t['analysis']['proposals']:p.pop('owner',None)
    for c in t['cases']:
        for k in ('owner','manual_due','manual_label','internal_due','final_due','coordinated','scheduled','commit','due_source','final_source','next_due'):
            c.pop(k,None)
        if c['label']=='Dokumen':
            original=t['messages'][c['start']-1]['text']
            if life.has('invoice|faktur',original):c['topic']='Salinan invoice' if 'invoice' in original.lower() else 'Pengiriman ulang faktur'
        c['events']=[]
        c['commitments']=[]
        c['flow']={}
        c['due']=''
        if c['closed']:
            c.update(stage=DONE,ignored=c['stage']=='Diabaikan',reminder='',confirm=False,notice=None,reference=None)
    sync(t)

# Only a staff promise to communicate can become overdue. A stated visit or
# check time can trigger a reminder, but cannot establish that promise.
CALL=r'\b(?:mengabari|kabari|kabarkan|kabar(?:i)? kembali|beri(?:kan)? kabar|memberi(?:kan)? kabar|infokan|beri info|memberi info|update|menghubungi (?:anda|bapak|ibu|pak|bu)|hubungi kembali|konfirmasi kembali|mengirim(?:kan)? (?:invoice|faktur|salinan)|kirim(?:kan)? (?:invoice|faktur|salinan))\b'
def commitments(e):
    text=e['text'];at=e['at']
    if e['role']!='staf' or e['kind'] in ('waiting','cancel'):return None,None
    reminder=notice=None
    clauses=re.split(r'(?<=[.!?])\s+|[,;]\s*|\s+(?:dan|lalu|kemudian)\s+(?=(?:kami|saya|nanti|akan|memberi|mengabari|kabari))',text,flags=re.I)
    for phrase in clauses:
        if life.has(r'belum bisa|tidak bisa|mungkin|apabila|jika|\?|kalau |opsi |belum pasti|belum dapat|tidak akan|belum ada',phrase):continue
        date,when=life.timing(phrase,at)
        is_call=life.has(CALL,phrase) and not life.has(r'(?:sudah|telah|selesai) .{0,18}(?:kabar|hubungi|kirim|infokan|update)',phrase)
        if is_call and life.has(r'akan|kami|saya|nanti|paling lambat|memberi|mengabari|segera|besok|hari ini',phrase):
            if life.has(r'(?:setelah|sesudah|usai|menunggu) .{0,40}(?:cek|periksa|servis|hasil)',phrase):
                when=date=''
            notice=dict(mid=e['mid'],when=when,date=date,title='Memberi kabar kepada pelanggan',text=phrase.strip())
        elif date and life.has(r'jadwal|periksa|pengecekan|cek|servis|dipasang|dilakukan|datang|slot|kunjungan|pergantian|penggantian',phrase) and not life.has('hubungi|menghubungi|koordinasi|teruskan',phrase):
            reminder=dict(mid=e['mid'],when=when,date=date,title='Waktu layanan',text=phrase.strip())
    if e.get('anchor') or (e['kind']=='schedule' and not reminder and not notice):
        reminder=dict(mid=e['mid'],when=e['when'],date=e['date'],title='Waktu layanan',text=text)
    if not notice and e['kind']=='notify' and not reminder and not life.has('admin|gudang|bengkel|tim |belum|tidak|mungkin',text):
        notice=dict(mid=e['mid'],when=e['when'],date=e['date'],title='Memberi kabar kepada pelanggan',text=text)
    return reminder,notice

def replay(c,events):
    stage=REPLY;notice=reference=plan=None;proof={f"M{c['start']:03d}"}
    confirm=False;history=[];last=None
    def release(status,e):
        nonlocal notice
        if notice:
            notice.update(status=status,end=e['at'],by=e['mid'])
            if notice['when'] and status=='Kabar disampaikan':
                notice['delay']=max(0,int((dt.datetime.fromisoformat(e['at'])-dt.datetime.fromisoformat(notice['when'])).total_seconds()/60))
            notice=None
    for e in events:
        k=e['kind']
        if k=='ack':continue
        if e.get('anchor'):proof.add(e['anchor'])
        proof.add(e['mid'])
        last=e
        if e['role']=='pelanggan':
            if k=='complete':
                stage=FOLLOW;confirm=True
            else:
                stage=REPLY;confirm=False
            continue
        stage=WAIT if k=='waiting' else FOLLOW
        if k in ('work','update','coordinated') and life.has(r'sedang|masih menunggu|belum tersedia|belum ada hasil|sudah kami teruskan|belum ada konfirmasi|masih dalam',e['text']):
            release('Kabar disampaikan',e)
        if k in ('contact','plan'):plan=dict(mid=e['mid'],text=e['text'],date=e['date'])
        elif k in ('coordinated','schedule','complete','cancel','work'):plan=None
        if k=='complete':
            release('Kabar disampaikan',e)
            reference=None;confirm=True
        elif k=='cancel':
            reference=None;confirm=True
        elif k in ('waiting','work','plan','contact','schedule','notify'):
            confirm=False
        ref,new=commitments(e)
        if ref:
            reference=ref
            if c['label']=='Jadwal servis' and ref['when']:
                confirm=True
                release('Kabar disampaikan',e)
        if new:
            if not notice or new['when'] or not notice['when'] or life.has('diubah|digeser|diundur|ganti',e['text']):
                release('Diperbarui',e)
                notice=dict(new,status='Aktif');history.append(notice)
            confirm=False
    c.update(stage=stage,confirm=confirm,plan=plan,reference=reference,notice=notice,commitments=history,
             evidence=sorted(proof,key=num),promise_id=notice['mid'] if notice else '',
             flow=dict(events=events,agenda=reference,notice=notice,last=last),
             due=notice['when'] if notice else '',reminder=reference['when'] if reference and not confirm else '')

def sentiment(t):
    for m in reversed(t['messages']):
        if m['role']!='pelanggan':continue
        if life.has('kecewa|lambat sekali|tidak puas|kurang puas|mengecewakan|buruk|parah|kesal|lama sekali|belum juga',m['text']):return 'Negatif',m['id']
        if life.has(r'pelayanan(nya)? ramah|servis(nya)? bagus|sangat puas|layanan(nya)? baik|sangat membantu|memuaskan',m['text']):return 'Positif',m['id']
    return 'Netral',None

def sync(t):
    a=t['analysis'];items={key(c):c for c in needs(t)}
    streams={k:[] for k in items};ambiguous=[]
    for no,m in enumerate(t['messages'],1):
        hint=t.get('signal_history',{}).get(m['id'])
        e=event(m,hint['kind'] if hint else '')
        live={k:c for k,c in items.items() if c['start']<=no}
        known={key(x):x for x in t['cases'] if x['closed'] and x['start']<=no<=x.get('through',0)}
        known.update(live)
        selected=anchor_time(t,no,m,e,known) or life.choose(m,known,ai,hint)
        if booking_request(t,m):selected=[k for k in known if k[0]=='Jadwal servis'] or selected
        if len(known)>1 and not selected and e['kind'] not in ('','request','ack','update'):ambiguous.append(m['id'])
        for k in live:
            if k in selected and e['kind']:streams[k].append(e)
    for k,c in items.items():replay(c,streams[k])
    msg=t['messages'][-1]
    cue=life.classify(msg,t.get('signal_history',{}).get(msg['id'],{}).get('kind',''))
    customer=msg['role']=='pelanggan'
    positive=not items and 4 in ai.tags(msg['text']) and '?' not in msg['text']
    answered=t.get('handled')==msg['id']
    respond=customer and cue not in ('ack','complete') and not positive and not a['blocked'] and not answered
    mentioned=[x for x in ai.tags(msg['text']) if x!=4]
    multi=len(items)>1 and respond and not a['critical'] and (not mentioned or len(mentioned)>1 or life.has(r'keduanya|kedua permintaan|semua permintaan',msg['text']))
    if a['blocked']:
        for c in items.values():c['stage']=FOLLOW
    if multi:
        topics=[c['topic'].lower() for c in items.values()]
        phrase=', '.join(topics[:-1])+' dan '+topics[-1]
        a['reply']='Baik, kami akan memeriksa perkembangan '+phrase+' dan mengabari Bapak/Ibu setelah mendapat konfirmasi.'
    if not respond:a['reply']=''
    elif not a['reply']:a['reply']='Terima kasih atas informasinya. Kami akan memeriksa kembali permintaan Bapak/Ibu.'
    if a['blocked']:action='Hormati permintaan untuk tidak dihubungi. Periksa catatan secara internal.'
    elif any(c['priority']=='Kritis' for c in items.values()):action=ai.RISK
    elif multi:action='Sampaikan perkembangan kedua permintaan dalam satu balasan.' if len(items)==2 else 'Rangkum perkembangan tiap permintaan dalam satu balasan.'
    elif respond and not items:action='Tanyakan informasi yang masih diperlukan melalui kanal asal.'
    elif not items:action='Tidak ada tindak lanjut yang masih terbuka.'
    elif respond:action='Periksa informasi dan balas melalui kanal asal.'
    else:action='Pastikan pelanggan menerima kabar untuk setiap permintaan.'
    if respond:chat=REPLY
    elif not items:chat=WAIT if not customer and cue=='waiting' else DONE
    elif any(c['stage']==REPLY for c in items.values()):chat=REPLY
    elif all(c['stage']==WAIT for c in items.values()):chat=WAIT
    else:chat=FOLLOW
    sent,source=sentiment(t)
    t['workflow']=dict(chat=chat,respond=chat==REPLY,multi=multi,unlinked=ambiguous,action=action,positive=positive or (not t['cases'] and sent=='Positif'),sentiment=sent,sentiment_id=source)
    if a['source']=='offline' and not a['critical']:
        a['summary']=' • '.join(c['topic']+' · '+c['stage'] for c in items.values()) or ('Apresiasi layanan.' if t['workflow']['positive'] else action)
        t['memory']=a['summary']

def project(t,now):
    blocked=t['analysis']['blocked']
    for c in t['cases']:
        c['late']=bool(not c['closed'] and not blocked and c['due'] and c['due']<now)
        c['nudge']=bool(not c['closed'] and not blocked and c.get('reminder') and c['reminder']<=now)
        if c['closed']:c['step']=c['result']
        elif blocked:c['step']=t['workflow']['action']
        elif c['priority']=='Kritis':c['step']=ai.RISK
        elif c['confirm']:c['step']='Periksa bukti bahwa kebutuhan terpenuhi dan pelanggan telah menerima informasi.'
        elif c['stage']==WAIT:c['step']='Tunggu informasi yang diminta dari pelanggan.'
        elif c['late']:c['step']='Janji memberi kabar terlewati. Sampaikan perkembangan yang sudah dipastikan.'
        elif c['stage']==FOLLOW and c.get('plan') and c['label']=='Dokumen':c['step']='Tanyakan status pengiriman dokumen dan beri kabar kepada pelanggan.'
        elif c['stage']==REPLY:c['step']='Balas melalui kanal asal. Pastikan informasi sudah benar.'
        elif c['nudge']:c['step']='Waktu layanan sudah tiba. Cek hasilnya lalu kabari pelanggan.'
        else:c['step']={'Suku cadang':'Minta konfirmasi ketersediaan, lalu beri kabar kepada pelanggan.','Dokumen':'Pastikan dokumen diterima oleh pelanggan yang berhak.','Jadwal servis':'Pastikan pelanggan menerima konfirmasi waktu kunjungan.','Keluhan servis':'Periksa perkembangan keluhan dan beri kabar kepada pelanggan.','Garansi':'Sampaikan hasil verifikasi garansi kepada pelanggan.'}.get(c['label'],'Periksa perkembangan dan kabari pelanggan.')
    w=t['workflow']
    w['suggestion']=''
    if not blocked and not any(c['priority']=='Kritis' for c in needs(t)) and w['chat']==FOLLOW:
        pending=[c for c in needs(t) if not c.get('confirm') and c['stage']==FOLLOW]
        if pending:
            topics=', '.join(c['topic'].lower() for c in pending)
            lead='Mohon maaf atas keterlambatan kami memberi kabar.' if any(c['late'] for c in pending) else 'Terima kasih sudah menunggu.'
            w['suggestion']=lead+' Kami akan memeriksa perkembangan terkait '+topics+' dan mengabari Bapak/Ibu setelah mendapat kepastian.'
    return t
