"""Transactional single-user simulation. The model has no write or delivery tools."""
import csv, datetime as dt, io, json, os, sqlite3, threading, uuid
from contextlib import closing,contextmanager
from pathlib import Path
import copilot as ai
import tracking as tr
from copilot import LEVELS
PORT=8746
NAME='Lintas-v6'
DB=os.getenv('DEMO_DB','data/lintas.sqlite3')
FILES=['armada.csv','perintah_kerja.csv','interaksi.csv','stok_demo.json','panduan.json','skenario.json']
START='2026-12-21T14:20'
SEEDS=json.loads(Path('data/skenario.json').read_text())
def rows(name):
    with open('data/'+name+'.csv',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
FLEET={r['unit']:r for r in rows('armada')}
ORDERS={r['wo']:r for r in rows('perintah_kerja')}
SESSION=threading.local()
LOCK=threading.RLock()
@contextmanager
def workspace(practice):
    prev=getattr(SESSION,'practice',False)
    SESSION.practice=practice
    try:yield
    finally:SESSION.practice=prev

PENDING=set()
@contextmanager
def db():
    with LOCK,closing(sqlite3.connect(DB+'.latihan.sqlite3' if getattr(SESSION,'practice',False) else DB)) as c,c:yield c
def save(c,t):
    t.setdefault('stream_key',t.get('version') or uuid.uuid4().hex)
    t['version']=uuid.uuid4().hex
    c.execute('insert or replace into conversations values(?,?)',(t['id'],json.dumps(t,ensure_ascii=False)))
def decode(raw):
    t=json.loads(raw)
    return t
def read(c):return [decode(r[0]) for r in c.execute('select body from conversations order by id')]
def clock(c):return c.execute('select value from clock').fetchone()[0]
def get(c,d):
    row=c.execute('select body from conversations where id=?',(d['id'],)).fetchone()
    if not row:raise ValueError('Percakapan tidak ditemukan.')
    t=decode(row[0])
    if d.get('version')!=t['version']:raise ValueError('Percakapan berubah. Muat ulang untuk memeriksa pesan terbaru.')
    return t
def init():
    with db() as c:
        c.executescript('''create table if not exists conversations(id text primary key,body text not null);
        create table if not exists clock(value text);
        create table if not exists analyses(id integer primary key,thread text,at text,body text);''')
        if not read(c):seed(c)
        for t in read(c):
            if t.get('schema')!=6:
                tr.migrate(t);save(c,t)
def log(t,at,what):t['log'].append(dict(at=at,what=what))
def new_thread(wo,alias,pic,channel,n):
    r=ORDERS[wo];v={**r,**FLEET[r['unit']]}
    h=[o for o in ORDERS.values() if o['unit']==v['unit'] and o['tanggal']<=r['tanggal']]
    return dict(schema=6,id=f'C{n:03d}',alias=alias,pic=pic,vehicle=v,history=h,channel=channel,messages=[],cases=[],log=[],memory='',analysis=None)
def append(t,role,text,at):
    mid='M%03d'%(len(t['messages'])+1)
    t['stream_key']=uuid.uuid4().hex
    t['messages'].append(dict(id=mid,at=at,role=role,text=text))
    log(t,at,mid+' · '+('Balasan disetujui staf dalam simulator' if role=='staf' else 'Pesan simulasi pelanggan'))
def analyzed(t,now,analysis):
    analysis.update(at=now,last_id=t['messages'][-1]['id'])
    t['analysis']=analysis
    t.setdefault('signal_history',{}).update(analysis.get('signals',{}))
    tr.register(t)
    t['memory']=analysis['summary']
    if analysis['source'] in ('sample','openai'):
        t['long_summary']=analysis['summary']
        t['summary_at']=now
def seed(c):
    c.execute('delete from clock');c.execute('insert into clock values (?)',(START,))
    c.execute('delete from conversations');c.execute('delete from analyses')
    for i,s in enumerate(SEEDS):
        t=new_thread(s['wo'],s['alias'],s['pic'],s['channel'],i+1)
        intro=i==0 and getattr(SESSION,'practice',False)
        for who,day,hh,note in (s['chat'][:2] if intro else s['chat']):
            at=('2026-12-21' if day=='Senin' else '2026-12-18')+'T'+hh
            append(t,who,note,at)
            if s.get('multi') and who=='pelanggan':
                analyzed(t,at,ai.analyze(t,at,'offline'))
        a=ai.analyze(t,at,'offline')
        snapshot=Path('data/contoh_sol.json')
        if intro:
            a.update(proposals=[],reply='',summary='Servis dinilai baik. Belum ada permintaan tindak lanjut.')
        elif i==0 and snapshot.exists():
            sample=json.loads(snapshot.read_text())
            a=ai.validate(t,ai.context(t,at),sample['output'],sample['traces'])
            a.update(source='sample',usage=sample['usage'],error='',context_size=len(t['messages']))
        analyzed(t,at,a)
        save(c,t)
def field(d,k,n=600,choices=None):
    s=d[k]
    if not isinstance(s,str) or not 0<len(s.strip())<=n or (choices and s not in choices):raise ValueError('Periksa isian '+k)
    return s.strip()
def export(ts):
    out=io.StringIO()
    w=csv.writer(out)
    w.writerow(['ID','Akun','WO','Unit','Kategori','Kebutuhan','Prioritas','Status CC','Sentimen percakapan','Waktu layanan WIB','Janji kabar WIB','Janji lewat','Bukti','Catatan CC','Hasil','Ditutup'])
    for t in ts:
        for c in t['cases']:
            if c.get('ignored'):continue
            vals=[c['id'],t['alias'],t['vehicle']['wo'],t['vehicle']['unit'],c['label'],c['topic'],c['priority'],c['stage'],t['workflow']['sentiment'],(c.get('reference') or {}).get('when',''),c['due'],'Ya' if c['late'] else 'Tidak',','.join(c['evidence']),c.get('memo',''),c['result'],c['closed']]
            w.writerow(["'"+s if s.lstrip().startswith(('=','-','+','@')) else s for s in vals])
    return out.getvalue().encode('utf-8-sig')
def run_analysis(d):
    with db() as c:
        now=clock(c);t=tr.project(get(c,d),now)
        mode=field(d,'mode',choices=['openai','offline'])
        if t['version'] in PENDING:raise ValueError('Analisis sedang berjalan.')
        PENDING.add(t['version'])
    try:
        a=ai.analyze(t,now,mode)
        with db() as c:
            current=c.execute('select body from conversations where id=?',(t['id'],)).fetchone()
            if not current or json.loads(current[0])['version']!=d['version'] or clock(c)!=now:return {'stale':True}
            analyzed(t,now,a)
            c.execute('insert into analyses(thread,at,body) values(?,?,?)',(t['id'],now,json.dumps(a)))
            log(t,now,('OpenAI' if a['source']=='openai' else 'Mode offline')+' · '+a['summary'])
            save(c,t);return {'source':a['source'],'error':a['error']}
    finally:
        with LOCK:PENDING.discard(d['version'])
def api(path,d,write):
    if write and path=='analyze':return run_analysis(d)
    with db() as c:
        now=clock(c);ts=[tr.project(t,now) for t in read(c)]
        if not write:
            if path=='state':
                stats=[json.loads(a[0]) for a in c.execute('select body from analyses')]
                return dict(threads=ts,now=now,ready=ai.READY,model=ai.MODEL,delay=ai.DELAY,mode='openai' if ai.READY else 'offline',
                            labels=tr.CATEGORIES,stages=tr.STAGES,levels=LEVELS,files=FILES,
                            metrics=dict(total=len(stats),live=sum(a['source']=='openai' for a in stats),errors=sum(bool(a['error']) for a in stats),
                                         tokens=sum(sum(a['usage'].values()) for a in stats)),
                            orders=[{**o,**FLEET[o['unit']]} for o in list(ORDERS.values())[-60:][::-1] if not any(t['vehicle']['wo']==o['wo'] for t in ts)])
            if path=='export':return export(ts)
            if path=='history':
                get(c,d)
                return [json.loads(a[0]) for a in c.execute('select body from analyses where thread=? order by id desc limit 20',(d['id'],))]
            raise ValueError('Rute tidak dikenal.')
        if path=='reset':seed(c);return {}
        if path=='advance':
            if type(d['minutes'])!=int or d['minutes'] not in [30,60,1090,1440,10080]:raise ValueError('Interval tidak valid.')
            after=(dt.datetime.fromisoformat(now)+dt.timedelta(minutes=d['minutes'])).isoformat(timespec='minutes')
            c.execute('update clock set value=?',(after,))
            return {}
        if path=='new':
            wo=field(d,'wo',choices=ORDERS)
            if any(t['vehicle']['wo']==wo for t in ts):raise ValueError('Gunakan percakapan WO yang sudah ada.')
            t=new_thread(wo,FLEET[ORDERS[wo]['unit']]['akun'],field(d,'pic',36),field(d,'channel',choices=['Chat','Email','Telepon']),len(ts)+1)
        elif path=='message' and d.get('stream_key'):
            t=next((t for t in ts if t['id']==d.get('id')),None)
            if not t or d['stream_key']!=t.get('stream_key',t['version']):raise ValueError('Ada pesan baru. Tinjau kembali sebelum mengirim.')
        else:t=get(c,d)
        if path in ('new','message'):
            role='pelanggan' if path=='new' else field(d,'role',choices=['staf','pelanggan'])
            if role=='staf':
                if d.get('approved') is not True:raise ValueError('Staf harus menyetujui draf.')
                if any(ai.OPTOUT.search(m['text']) for m in t['messages'] if m['role']=='pelanggan'):raise ValueError('Pelanggan meminta tidak dihubungi.')
            text=field(d,'text',1400)
            append(t,role,text,now)
            analyzed(t,now,ai.analyze(t,now,'offline'))
            if d.get('mode')=='openai' and ai.READY and not t['analysis']['critical']:t['analysis']['provisional']=True
        elif path=='care':
            if any(k in d for k in ('owner','stage','due','assignee','schedule')):raise ValueError('Hanya catatan Customer Care yang dapat diubah.')
            tr.project(t,now)
            item=next((x for x in tr.needs(t) if x['id']==d['case']),None)
            if not item:raise ValueError('Kebutuhan tidak aktif.')
            if t['analysis'].get('provisional'):raise ValueError('Tunggu analisis atau beralih ke mode offline.')
            kind=field(d,'kind',choices=['memo','finish','ignore'])
            text=field(d,'note')
            if kind=='memo':
                priority=field(d,'priority',choices=LEVELS)
                if item['priority']=='Kritis' and priority!='Kritis':raise ValueError('Indikasi keselamatan perlu ditinjau.')
                item.update(memo=text,corrected=True,priority=priority)
                event='Catatan CC · '+priority
            else:
                if kind=='ignore' and item['priority']=='Kritis':raise ValueError('Indikasi keselamatan tidak dapat diabaikan.')
                if kind=='finish' and d.get('verified') is not True:raise ValueError('Konfirmasikan hasil dengan bukti terlebih dahulu.')
                item.update(stage=tr.DONE,closed=now,through=len(t['messages']),result=text,ignored=kind=='ignore',confirm=False)
                for x in item.get('commitments',[]):
                    if x['status']=='Aktif':x.update(status='Ditutup oleh CC' if kind=='finish' else 'Diabaikan',end=now)
                item['notice']=None
                if not tr.needs(t) and kind=='finish':t['handled']=t['messages'][-1]['id']
                event='Dikonfirmasi selesai' if kind=='finish' else 'Deteksi diabaikan'
            log(t,now,item['id']+' · '+event+' · '+text)
            tr.sync(t)
        elif path=='lookup':
            key=field(d,'tool',choices=[a['name'] for a in ai.TOOLS])
            return ai.tools(t,key,dict(part=d.get('part',''),query=d.get('query','')),now)
        else:raise ValueError('Rute tidak dikenal.')
        save(c,t)
        return dict(id=t['id'],version=t['version'])
