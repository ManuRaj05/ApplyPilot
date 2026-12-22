from pathlib import Path
import shutil,io,base64,re
root=Path(__file__).resolve().parent
model=root/'model'
assets={'/wllama.js':('wllama.js','text/javascript'),'/single.wasm':('single.wasm','application/wasm'),'/multi.wasm':('multi.wasm','application/wasm'),'/qwen.gguf':('qwen2.5-0.5b-instruct-q4_k_m.gguf','application/octet-stream')}
def serve(h):
 name,mime=assets[h.path]
 p=model/name
 if not p.exists():return h.send_error(404)
 h.send_response(200)
 h.send_header('Cross-Origin-Resource-Policy','same-origin')
 h.send_header('Content-Type',mime)
 h.send_header('Content-Length',str(p.stat().st_size))
 h.end_headers()
 with p.open('rb') as f:shutil.copyfileobj(f,h.wfile,1024*1024)
def context(profile):
 from pypdf import PdfReader
 t=' '.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(base64.b64decode(profile['pdf']))).pages)
 t=' '.join(t.split())
 start=t.upper().find('PROJECTS ')
 if start<0:start=t.upper().find('TECHNICAL SKILLS')
 if start<0:start=0
 selection=t[start:start+1150]
 return dict(facts=selection,profile={k:profile.get(k,'') for k in ['fullname','degree','previous','previous_title','training','customer','skills','country','location']})
