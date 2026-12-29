"""Local demo API. Static files and explicitly allowlisted CSV downloads only."""
import os,sys,webbrowser,threading,json,mimetypes,traceback
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
os.chdir(Path(__file__).resolve().parent)
import engine, gateway

class Handler(BaseHTTPRequestHandler):
    def respond(self,b,typ='application/json',code=200,filename=None):
        self.send_response(code)
        self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(b)))
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-src 'self'; frame-ancestors 'self'; base-uri 'none'")
        self.send_header('Cache-Control','no-store')
        if filename:self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        self.end_headers()
        self.wfile.write(b)
    def handle_request(self,write):
        try:
            port=self.server.server_port
            hosts=['127.0.0.1:'+str(port),'localhost:'+str(port)]
            if self.headers.get('Host') not in hosts or self.headers.get('Origin') not in [None]+['http://'+h for h in hosts]:
                raise ValueError('Akses hanya dari aplikasi lokal.')
            url=urlsplit(self.path)
            if url.path.startswith('/api/'):
                if write:
                    size=int(self.headers.get('Content-Length',0))
                    if size>32000 or self.headers.get_content_type()!='application/json':raise ValueError('Permintaan tidak valid.')
                    data=json.loads(self.rfile.read(size))
                else:data={k:v[-1] for k,v in parse_qs(url.query).items()}
                if not isinstance(data,dict):raise ValueError('Format tidak valid.')
                result=gateway.route(url.path[5:],data,write)
                if isinstance(result,bytes):return self.respond(result,'text/csv; charset=utf-8',filename=engine.NAME+'-export.csv')
                return self.respond(json.dumps(result,ensure_ascii=False,allow_nan=False).encode())
            name={'/demo':'demo.html','/simulator':'simulator.html','/dashboard':'index.html'}.get(url.path,url.path[1:] or 'index.html')
            if name in engine.FILES:
                return self.respond((Path('data')/name).read_bytes(),'application/json' if name.endswith('.json') else 'text/csv; charset=utf-8',filename=name)
            if '/' not in name and '\\' not in name and (Path('static')/name).is_file():
                return self.respond((Path('static')/name).read_bytes(),mimetypes.guess_type(name)[0] or 'application/octet-stream')
            self.respond(b'{}',code=404)
        except (ValueError,TypeError,KeyError,IndexError,AttributeError) as e:
            self.respond(json.dumps({'error':str(e) or 'Masukan tidak sah'}).encode(),code=400)
        except (BrokenPipeError,ConnectionResetError):pass
        except Exception:
            traceback.print_exc()
            self.respond(b'{"error":"Periksa log Terminal."}',code=500)
    def do_GET(self):self.handle_request(False)
    def do_POST(self):self.handle_request(True)
    def log_message(self,*a):pass
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT',engine.PORT))),Handler)
    gateway.init()
    url='http://127.0.0.1:'+str(server.server_port)
    print(engine.NAME,'•',url,'• Ctrl+C untuk berhenti',flush=True)
    if '--open' in sys.argv:webbrowser.open(url+'/demo')
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
