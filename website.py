from routes import detect
from contextlib import closing
from pathlib import Path
import csv,hashlib,sys,json,re,html,io,zipfile,sqlite3,subprocess,threading,webbrowser,time
import xml.etree.ElementTree as ET
from datetime import date
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
B=Path(__file__).resolve().parent
sys.path[:0]=[str(B/'lib'),str(B/'pdf_lib')]
from bs4 import BeautifulSoup
DB=B/'tracker.sqlite'
PORT=8765
URL=f'http://127.0.0.1:{PORT}'
terms='AWS|Azure|GCP|Linux|Docker|Kubernetes|Terraform|Ansible|Jenkins|CI/CD|Git|GitHub Actions|GitLab|Helm|Prometheus|Grafana|CloudFormation|Networking|Bash|PowerShell|Python|Java|Go|JavaScript|TypeScript|React|Node.js|SQL|PostgreSQL|MongoDB|Redis|FastAPI|Flask|Django|Spring Boot|REST|API|LLM|RAG|LangChain|OpenAI|Machine Learning|Pandas|Nginx|EC2|S3|IAM|VPC|CloudWatch|Argo CD|Monitoring|Troubleshooting|Automation|Communication|Debugging|Microservices|Jira|JSON|HTML|CSS|Tailwind|C++|DNS|TCP/IP|SSL|AI agents|Embeddings|Vector databases|System design|Data pipelines|Scripting|DevOps|SSH|Loki|GitOps|K3s|IaC|Playwright|Selenium|Next.js|Express|HTTP|Windows|Troubleshooting|Observability|CloudWatch|Bicep|Power BI|Puppet|Vagrant|Configuration management|Load balancing|Virtual machines|OpenTelemetry|Kibana|ELK|Data structures|Algorithms|Django|Deep learning|Prompt engineering|Generative AI|NLP|Data science|Data engineering|GraphQL|n8n|Webhooks|Chatbots|Data analysis|Cloud security|Incident response'.split('|')
aliases={'IaC':'infrastructure as code','Generative AI':'genai','AWS':'amazon web services','GCP':'google cloud( platform)?','Kubernetes':'k8s','CI/CD':r'ci[ /-]+cd|continuous (integration|delivery|deployment)','Bash':'shell scripting','API':'apis','LLM':'llms|large language models?','RAG':'retrieval.augmented generation','Go':'golang','REST':'restful','Node.js':'nodejs','Argo CD':'argocd','SQL':'mysql|postgresql','Git':'github|gitlab','AI agents':'agentic ai','Machine Learning':'ml'}
patterns={k:re.compile(r'(?<![\w+])(?:'+re.escape(k)+'|'+aliases.get(k,re.escape(k))+r')(?![\w+])',re.I) for k in terms}
def skills(t):
 return {k for k,p in patterns.items() if p.search(t) and (k!='Go' or re.search(r'\b(?:Go|[Gg]olang)\b',t))}
def extract(data,ext):
 if len(data)>6000000:raise ValueError()
 if ext=='pdf':
  from pypdf import PdfReader
  pdf=PdfReader(io.BytesIO(data))
  if len(pdf.pages)>25:raise ValueError()
  t=' '.join(p.extract_text() or '' for p in pdf.pages)
 elif ext=='docx':
  z=zipfile.ZipFile(io.BytesIO(data))
  if z.getinfo('word/document.xml').file_size>10000000:raise ValueError()
  t=' '.join(ET.fromstring(z.read('word/document.xml')).itertext())
 elif ext=='txt':t=data.decode('utf-8-sig')
 else:raise ValueError()
 if len(t.strip())<12:raise ValueError()
 return sorted(skills(' '.join(t.split())))
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
names={'hindutone.com':'HinduTone','careers.mhtechin.com':'MHTECHIN','careers.kubenine.com':'KubeNine','vsolutionsinc.com':'V Solutions','cogfocus.com':'CogFocus','dm.hexahome.in':'Hexadecimal Software'}
def identity(company,title,place):
 co=re.sub(r'\b(private|pvt|limited|ltd|inc|llp|llc|technologies|solutions|software)\b','',company.lower())
 co=re.sub('[^a-z0-9]','',co) or company.lower()
 family='fde' if re.search(r'forward.deplo|\bfde\b',title,re.I) else 'devops' if re.search('dev.?ops',title,re.I) else 'cloud' if re.search('cloud|site.reliability|sre',title,re.I) else ' '.join(title.lower().split())
 level='intern' if re.search(r'\bintern(ship)?\b',title,re.I) else 'job'
 city=place.lower().replace('bangalore','bengaluru').replace('cochin','kochi')
 return '|'.join([co,family,level,'remote' if 'remote' in city else city])
def listing(r):
 u=r['Link']; h=urlsplit(u).hostname
 if not u.startswith('https://') or not h:return
 t=r['Title']; place=r['Location'].replace('Bangalore','Bengaluru')
 parts=re.split(r'\s+at\s+',t,maxsplit=1,flags=re.I)
 company=parts[-1] if len(parts)==2 else names.get(h,h)
 title=re.sub(r' Jobs$| – Careers$| — Hexadecimal Software$','',' '.join(parts[0].split()))
 path=B/'cache'/digest(u)
 body=''; deadline=''
 route,recipient=r.get('Route') or 'Check source',r.get('Recipient','')
 if path.exists():
  s=BeautifulSoup(path.read_bytes().decode('utf8','replace'),'html.parser')
  route,recipient=detect(s)
  for el in s.select('script[type="application/ld+json"]'):
   try:j=json.loads(el.string)
   except Exception:continue
   if isinstance(j,dict) and j.get('@type')=='JobPosting':
    deadline=(j.get('validThrough') or '')[:10]
    if j.get('description'):body=BeautifulSoup(html.unescape(j['description']),'html.parser').get_text(' ',strip=True)
  node=s.select_one('.show-more-less-html__markup, .internship_details')
  if node or s.article or not body:body=' '.join((node or s.select_one('article,main') or s).stripped_strings)
  body=re.split(r'Related Jobs|Related articles|Apply for this position',body,flags=re.I)[0]
 tech=sorted(skills(title+' '+body)) if body else json.loads(r.get('Skills') or '[]')
 deadline=deadline or r.get('Expiry','')
 return dict(route=route,recipient=recipient,adapter=live.supported(u),id=identity(company,title,place),company=company,title=title,place=place,group=r['Group'],url=u,pay=r['Pay'],source=h,skills=tech,deadline=deadline,expired=bool(deadline and deadline<date.today().isoformat()),reason='No saved description' if not body else 'Check the employer and application route' if h in ['www.carrerlift.in','www.internshala.com','in.linkedin.com','infopark.in'] else 'Check that applications are still open')
def connect():
 c=sqlite3.connect(DB,timeout=10)
 c.executescript('CREATE TABLE IF NOT EXISTS applied(id TEXT PRIMARY KEY,day TEXT,job TEXT);CREATE TABLE IF NOT EXISTS verified(url TEXT PRIMARY KEY);CREATE TABLE IF NOT EXISTS profile(id INTEGER PRIMARY KEY,data TEXT);')
 return c
def mark(c,j,on):
 if on:c.execute('INSERT OR REPLACE INTO applied VALUES(?,?,?)',(j['id'],date.today().isoformat(),json.dumps(j)))
 else:c.execute('DELETE FROM applied WHERE id=?',(j['id'],))
def score(j,profile):
 need=set(j['skills']);have=set(profile)
 hits=sorted(need&have)
 return dict(j,hits=hits,missing=sorted(need-have),score=round(100*len(hits)/len(need)) if profile and len(need)>=4 else None)
def catalog():
 with (B/'jobs.csv' if (B/'jobs.csv').exists() else B/'examples.csv').open(encoding='utf-8-sig') as f:return [j for r in csv.DictReader(f) if (j:=listing(r))]
jobs=[]
status='Example listings · Refresh jobs to check current sources.' if not (B/'jobs.csv').exists() else ''
lock=threading.Lock()
def refresh():
 global jobs,status
 try:
  with closing(connect()) as c:p=personal.load(c)
  prefs={k:p.get(k,'') for k in ('roles','regions','employment_type','workmode')}
  subprocess.run([sys.executable,'-X','utf8',str(B/'collect.py'),'--preferences'],cwd=B,input=json.dumps(prefs).encode(),check=True,timeout=1800)
  updated=catalog()
  if updated:jobs=updated
  status='Refresh finished' if updated else 'No results returned. Showing previous list.'
 except subprocess.CalledProcessError as e:status='No matches retrieved. Previous list retained.' if e.returncode==3 else 'Refresh failed. Previous list retained.'
 except Exception:status='Refresh failed. Previous list retained.'
 finally:lock.release()
def state(c):
 profile=json.loads((c.execute('SELECT data FROM profile').fetchone() or ['[]'])[0])
 verified={r[0] for r in c.execute('SELECT url FROM verified')}
 applied={k:(day,json.loads(raw)) for k,day,raw in c.execute('SELECT * FROM applied')}
 rows=[dict(score(j,profile),verified=j['url'] in verified,day='') for j in jobs if j['id'] not in applied]
 rows.extend(dict(score(j,profile),verified=j['url'] in verified,day=d) for d,j in applied.values())
 rows.sort(key=lambda j:(-(j['score'] if j['score'] is not None else -1),-len(j['hits']),j['company']))
 from regions import choices
 prefs=personal.load(c)
 return dict(rows=rows,locations=choices(prefs.get('regions',''),[j['place'] for j in rows]),profile=profile,busy=lock.locked(),status=status)
import preview,personal,live,drafting
forms=json.loads((B/'forms.json').read_text(encoding='utf8'))
class App(BaseHTTPRequestHandler):
 def reply(self,data,kind='application/json',code=200):
  self.send_response(code)
  self.send_header("Cross-Origin-Opener-Policy","same-origin")
  self.send_header("Cross-Origin-Embedder-Policy","require-corp")
  self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval' blob:; worker-src 'self' blob:; style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'")
  self.send_header('Content-Type',kind+'; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.end_headers()
  self.wfile.write((json.dumps(data) if kind=='application/json' else data).encode())
 def do_GET(self):
  if self.headers.get('Host')!=URL[7:]:return self.send_error(403)
  if self.path in drafting.assets:return drafting.serve(self)
  if self.path=='/drafts':return self.reply((B/'drafts.html').read_text(encoding='utf8'),'text/html')
  if self.path=='/live':return self.reply(dict(live.last,opened=list(live.opened),busy=live.lock.locked(),sites={k:v[:3] for k,v in live.SITES.items()}))
  if self.path=='/profile':return self.reply((B/'profile.html').read_text(encoding='utf8'),'text/html')
  if self.path in ('/batch','/batch?selection=1'):return self.reply((B/'batch.html').read_text(encoding='utf8'),'text/html')
  if self.path=='/forms':
   with closing(connect()) as c:
    return self.reply([dict(j,fields=forms[j['url']]) for j in state(c)['rows'] if not j['day'] and not j['expired'] and j['url'] in forms])
  if self.path=='/':return self.reply((B/'board.html').read_text(encoding='utf8'),'text/html')
  if self.path!='/state':return self.send_error(404)
  with closing(connect()) as c:self.reply(state(c))
 def do_POST(self):
  if self.headers.get('Origin')!=URL or self.headers.get('Host')!=URL[7:]:return self.send_error(403)
  try:
   n=int(self.headers['Content-Length'])
   if not 0<=n<=6000000:raise ValueError()
   data=self.rfile.read(n)
   if self.path=='/ollama':
    from http.client import HTTPConnection
    prompt=json.loads(data)['prompt']
    if not isinstance(prompt,str) or len(prompt)>10000:raise ValueError()
    client=HTTPConnection('127.0.0.1',11434,timeout=150)
    try:
     client.request('POST','/api/generate',json.dumps(dict(model='llama3.2:3b',prompt=prompt,stream=False,options=dict(temperature=0.15,num_predict=180))),{'Content-Type':'application/json'})
     output=json.loads(client.getresponse().read(1000000))
     return self.reply(dict(answer=output['response']))
    finally:client.close()
   if self.path in ('/facts' ,'/save-drafts'):
    with closing(connect()) as c:
     profile=personal.load(c)
     if self.path=='/facts':return self.reply(drafting.context(profile))
     obj=json.loads(data)
     for name in ('letter_kube','letter_cog','letter_hindu','letter_hr','letter_ep','answer_hr'):
      if name in obj:profile[name]=obj[name]
     personal.save(c,profile);c.commit();return self.reply({'saved':True})
   if self.path=='/close-review':
    live.stop_review.set();return self.reply({'ok':True})
   if self.path in ('/live','/review'):
    ids=json.loads(data)
    with closing(connect()) as c:
     profile=personal.load(c)
     if self.path=='/review':
      blocked={live.supported(j['url']) for j in state(c)['rows'] if j['day'] or j['expired']}
      if any(k in blocked for k in ids):return self.reply({'error':'Applied or expired listing. Reload your dashboard.'},code=409)
    if not profile or not live.start(ids,profile,self.path=='/review',2 if self.headers.get('X-Windows')=='2' else 1):return self.reply({'error':'Invalid batch or busy'},code=409)
    return self.reply({'started':True})
   if self.path in ('/extension-profile','/personal','/save-profile','/preview','/extract-profile'):
    with closing(connect()) as c:
     if self.path=='/extension-profile':
      import base64
      p=personal.load(c)
      if p.get('letter_ep'):
       try:p['letterPDF']=base64.b64encode(live.letter_pdf(p['letter_ep'])).decode()
       except ValueError:pass
      return self.reply(p)
     if self.path=='/personal':return self.reply(personal.load(c))
     if self.path=='/save-profile':
      updated=json.loads(data)
      if updated:
       previous=personal.load(c)
       for key in ('worked_ep','office','discipline_fallback'):
        if key in previous:updated.setdefault(key,previous[key])
       if updated.get('pdf','')==previous.get('pdf',''):
        updated.update({k:v for k,v in previous.items() if k.startswith(('letter_','answer_'))})
      personal.save(c,updated);c.commit();return self.reply({'saved':True})
     if self.path=='/extract-profile':return self.reply(preview.extract_profile(data))
     try:vals=preview.extract_profile(data)
     except ValueError:vals={}
     return self.reply({**vals,**personal.autofill(personal.load(c))})
   with closing(connect()) as c:
    if self.path=='/resume':
     found=extract(data,self.headers.get('X-Format'))
     if not found:return self.reply({'error':'No recognized skills. Try plain text or check the document.'},code=400)
     c.execute('INSERT OR REPLACE INTO profile VALUES(1,?)',(json.dumps(found),))
    elif self.path=='/clear':c.execute('DELETE FROM profile')
    elif self.path=='/refresh':
     if lock.acquire(False):threading.Thread(target=refresh,daemon=True).start()
    elif self.path in ['/apply','/verify']:
     a=json.loads(data);j=next(x for x in state(c)['rows'] if x['url']==a['url'])
     if self.path=='/apply':mark(c,j,a['on'])
     else:c.execute('INSERT OR IGNORE INTO verified VALUES(?)' if a['on'] else 'DELETE FROM verified WHERE url=?',(j['url'],))
    else:return self.send_error(404)
    c.commit();self.reply(state(c))
  except Exception:self.reply({'error':'Could not process that request. Use a text-based PDF, DOCX or TXT under 6 MB.'},code=400)
if __name__=='__main__':
 jobs=catalog()
 try:server=ThreadingHTTPServer(('127.0.0.1',PORT),App)
 except OSError:
  print('Port 8765 is in use. Close the other server or reopen http://127.0.0.1:8765 if ApplyPilot is already running.')
  raise SystemExit(1)
 print(URL,flush=True)
 if '--open' in sys.argv:webbrowser.open(URL)
 server.serve_forever()
