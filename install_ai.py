HASHES={'wllama.js': '57e4e8825ecefe3215c4335d2e5fa8e62f3b4775b8fbe7a102dbc8cd8926d616', 'single.wasm': 'aced0c759f668e17d618114b8688bf55b32289dbdbd08b6e3254b0bc75838ad5', 'multi.wasm': 'f69f292f06d9c5c63ac447aac768c3d508fe7a56f0a7926bd12cc33370bc627d'}
from pathlib import Path
import hashlib,urllib.request,shutil,tarfile,io
model=Path(__file__).resolve().parent/'model'
model.mkdir(exist_ok=True)
print('Downloading the Wllama browser engine and Qwen 0.5B model. No personal data is sent.')
with urllib.request.urlopen('https://registry.npmjs.org/@wllama/wllama/-/wllama-2.4.0.tgz',timeout=120) as r:
 data=r.read()
with tarfile.open(fileobj=io.BytesIO(data)) as z:
 for src,dest in [('index.js','wllama.js'),('multi-thread/wllama.wasm','multi.wasm'),('single-thread/wllama.wasm','single.wasm')]:
  buf=z.extractfile('package/esm/'+src).read()
  if hashlib.sha256(buf).hexdigest()!=HASHES[dest]:raise RuntimeError('Unexpected library checksum')
  (model/dest).write_bytes(buf)
name='qwen2.5-0.5b-instruct-q4_k_m.gguf'
out=model/name
tmp=out.with_suffix('.part')
with urllib.request.urlopen('https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/'+name,timeout=180) as r,tmp.open('wb') as f:
 shutil.copyfileobj(r,f,1024*1024)
with tmp.open('rb') as f:
 if hashlib.file_digest(f,'sha256').hexdigest()!='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db':raise RuntimeError('Unexpected model checksum')
tmp.replace(out)
print('Installed. Reload AI drafts.')
