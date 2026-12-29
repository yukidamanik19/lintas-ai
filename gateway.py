"""Local channel adapter and dashboard synchronization. No delivery to external services."""
import threading, uuid
import engine

def token():return uuid.uuid4().hex

class Hub:
    def __init__(self,practice):
        self.practice=practice
        self.mode='offline' if practice or not engine.ai.READY else 'openai'
        self.lock=threading.RLock()
        self.revision=token()
        self.incoming=''
        self.last=''
        self.jobs={}
        self.busy=set()
        self.epoch=token()

    def pulse(self):
        return dict(revision=self.revision,incoming=self.incoming,last=self.last,mode=self.mode,
                    waiting=list(self.jobs),busy=list(self.busy),epoch=self.epoch)

    def cancel(self,key):
        job=self.jobs.pop(key,None)
        if job:job[0].cancel()

    def schedule(self,r):
        key=r['id']
        self.cancel(key)
        if self.mode!='openai':return
        with engine.db() as db:
            if not engine.get(db,r)['analysis'].get('provisional'):return
        task=threading.Timer(engine.ai.DELAY,self.background,args=(r,))
        task.daemon=True
        self.jobs[key]=(task,r['version'])
        task.start()

    def background(self,r):
        with engine.workspace(self.practice):
            with self.lock:
                key=r['id']
                if key not in self.jobs or self.jobs[key][1]!=r['version']:return
                self.jobs.pop(key)
                if self.mode!='openai':return
                self.busy.add(r['version']);self.revision=token()
            try:self.finish(r,'openai')
            except ValueError:pass  # A reset or a newer message invalidated this revision.

    def finish(self,d,mode):
        try:return engine.api('analyze',dict(d,mode=mode),True)
        finally:
            with self.lock:
                self.busy.discard(d['version'])
                self.revision=token()

    def clear_previews(self):
        for k in list(self.jobs):self.cancel(k)
        with engine.db() as db:
            for t in engine.read(db):
                if t['analysis'].pop('provisional',None):engine.save(db,t)

    def request(self,path,d,write):
        with engine.workspace(self.practice):
            with self.lock:
                if not write:
                    if path=='pulse':return self.pulse()
                    if path not in ('state','inbox'):return engine.api(path,d,False)
                    s=engine.api('state',{},False)
                    s.update(self.pulse())
                    if path=='state':return s
                    # The channel view gets no internal analysis, metrics, tasks or agent notes.
                    s['threads']=[dict(id=t['id'],stream_key=t.get('stream_key',t['version']),alias=t['alias'],
                        pic=t['pic'],channel=t['channel'],messages=t['messages'],
                        vehicle={k:t['vehicle'][k] for k in ('unit','wo','model','cabang')}) for t in s['threads']]
                    return {k:s[k] for k in ('threads','orders','now','revision','mode','epoch','last','incoming')}
                if path=='mode':
                    mode=engine.field(d,'mode',choices=['offline','openai'])
                    if mode=='openai' and not engine.ai.READY:raise ValueError('API belum tersedia.')
                    if mode=='offline':self.clear_previews()
                    self.mode=mode;self.revision=token()
                    return self.pulse()
                if path=='reset':
                    self.clear_previews()
                    engine.api('reset',{},True)
                    self.last=self.incoming=''
                    self.epoch=token();self.revision=token()
                    return {}
                if path=='analyze':
                    with engine.db() as db:engine.get(db,d)
                    if d['version'] in self.busy:raise ValueError('Analisis sedang berjalan.')
                    self.cancel(d['id'])
                    mode=self.mode
                    self.busy.add(d['version']);self.revision=token()
                else:
                    if path=='advance':
                        if self.jobs or self.busy:raise ValueError('Tunggu analisis selesai sebelum memajukan waktu.')
                    if path in ('ingest','create'):
                        if d.get('epoch')!=self.epoch:raise ValueError('Sesi berganti. Muat ulang kanal simulasi.')
                        k='new' if path=='create' else 'message'
                        if k=='message' and not d.get('stream_key'):raise ValueError('Pilih percakapan aktif.')
                        r=engine.api(k,dict(d,mode=self.mode),True)
                        self.last=r['id'];self.incoming=token()
                        self.schedule(r)
                    elif path in ('care','lookup','advance'):
                        r=engine.api(path,d,True)
                        if path=='lookup':return r
                    else:raise ValueError('Gunakan simulator untuk komunikasi.')
                    self.revision=token()
                    return r
            return self.finish(d,mode)

HUBS={False:Hub(False),True:Hub(True)}
def init():
    for key,hub in HUBS.items():
        with engine.workspace(key):
            engine.init()
            hub.clear_previews()

def route(path,d,write):
    practice=path.startswith('latihan/')
    return HUBS[practice].request(path[8:] if practice else path,d,write)
