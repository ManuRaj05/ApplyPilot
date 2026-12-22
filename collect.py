import re,json,hashlib,time,sys,csv,html,threading
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent/"lib"))
from bs4 import BeautifulSoup
base=Path(__file__).resolve().parent
cache=base/'cache'
cache.mkdir(exist_ok=True)
sources="""infopark.in/companies-job infopark.in/companies-job/infopark-kochi-phase-1 infopark.in/companies-job/infopark-kochi-phase-2 careers.kubenine.com/ hindutone.com/careers/ careers.mhtechin.com/ cogfocus.com/careers/ vsolutionsinc.com/careers/ dm.hexahome.in/careers technopark.in/job-search www.freshersworld.com/jobs/jobsearch/devops-jobs www.freshersworld.com/jobs/jobsearch/cloud-engineer-jobs www.freshersworld.com/jobs/jobsearch/forward-deployed-engineer-jobs www.thuyonx.in/ sigosoft.com/careers/ wellfound.com/role/l/devops-engineer/india www.foundit.in/search/devops-intern-jobs""".split()
boards="jumpcloud meesho mindtickle porter zeta".split()
green="cloudflare coinbase coursera databricks deliveroo duolingo elastic fivetran gitlab grafanalabs groww hackerrank mongodb newrelic okta purestorage rubrik slice stripe sumologic taboola toast twilio vercel zscaler".split()
def has(p,s):return bool(re.search(p,s,re.I))
role=r'dev.?ops|forward.deplo|\bfde\b|site.reliability|cloud.engineer|cloud.intern|\bsre\b'
prefs=json.loads(sys.stdin.buffer.read() or '{}') if '--preferences' in sys.argv else {}
def parts(key):return [x.strip().lower() for x in re.split('[,;\\n]',prefs.get(key,'')) if x.strip()]
def pattern(x):return re.escape(x).replace(r'\ ',r'[\s_-]+')
roles=parts('roles')
aliases={'devops':r'dev.?ops','fde':r'forward.deplo|\bfde\b','sre':r'site.reliability|\bsre\b'}
if roles:role='|'.join(aliases.get('fde' if x.startswith('forward deployed') else x,pattern(x)) for x in roles)
senior=r'\b(sr|senior|lead|principal|staff|manager|director|architect|iii|ii)\b'
log={}
locks={}
def get(url):
 p=cache/hashlib.sha256(url.encode()).hexdigest()
 if p.exists() and ('--offline' in sys.argv or time.time()-p.stat().st_mtime<43200):
  log[url]='cached';return p.read_bytes()
 if '--offline' in sys.argv:log[url]='miss';return b''
 host=urlsplit(url).netloc
 try:
  with locks.setdefault(host,threading.Lock()):
   time.sleep(.65)
   with urlopen(url,timeout=12) as r:d=r.read()
  p.write_bytes(d);log[url]='ok';return d
 except Exception as e:log[url]=str(e);return b''
def pool(fn,items):
 with ThreadPoolExecutor(7) as ex:return list(ex.map(fn,items))
def index(host):
 url='https://'+host
 s=BeautifulSoup(get(url).decode('utf8','replace'),'html.parser')
 links=[]
 for a in s.select('a[href]'):
  u=urljoin(url,a['href']).split('#')[0]
  path=urlsplit(u).path
  if urlsplit(u).netloc!=urlsplit(url).netloc or '?' in u or not u.startswith('https://'):continue
  if has('jobsearch|/service|/blog/[^/]+-guide',path):continue
  if (has(role,path) and not has(senior,path)) or '/jobs/apply/' in path:links.append(u)
 return list(dict.fromkeys(links))
sources.extend("infopark.in/companies-job?search="+q for q in ("devops","cloud","forward%20deployed","sre"))
urls=sorted(set(sum(pool(index,sources),[])))
pool(get,urls)
feeds=['https://boards-api.greenhouse.io/v1/boards/'+b+'/jobs?content=true' for b in green]+['https://api.lever.co/v0/postings/'+b+'?mode=json' for b in boards]
pool(get,feeds)

print(len(urls),'detail links',len(log),'sources and pages')
region=r'\b(tamil ?nadu|chennai|coimbatore|madurai|salem|tiruchirappalli|trichy|tirunelveli|erode|kerala|kochi|cochin|trivandrum|thiruvananthapuram|kozhikode|calicut|thrissur|hyderabad|secunderabad|bangalore|bengaluru)\b'
exact=r'dev.?ops|forward.deplo|\bfde\b'
locations=parts('regions')
if roles:exact=role
if locations:
 from regions import names
 patterns=[pattern(name) for x in locations if 'remote' not in x for name in names(x)]
 region=r'\b('+'|'.join(patterns)+r')\b' if patterns else '(?!)'
results={}
def consider(t,l,u,body):
 if not has(role,t) or has(senior,t) or not u.startswith('https://'):return
 if has(r'\b(?:[2-9]|\d{2})\+?\s*(?:(?:to|[-–])\s*\d+)?\s*(?:yrs|years)\b',body[:3500]) and not has(r'0[-–]2 years',body[:450]):return
 if has('applications (?:are )?closed|no longer accepting|position (?:is )?filled|job (?:has )?expired',body):return
 entry=re.search(r'\b(?:intern(?:ship)?|fresher[s]?|trainee|entry.level|new grad(?:uate)?|0\s*[-–]\s*1\s*(?:year|yr)s?)\b',t+' '+body[:450],re.I)
 if not entry:return
 intern=has(r'\bintern(ship)?\b',t)
 if prefs.get('employment_type')==('Full-time' if intern else 'Internship'):return
 mode=prefs.get('workmode','').lower()
 if mode=='remote' and not has('remote',l):return
 if mode in ('onsite','on-site') and has('remote|hybrid',l):return
 if mode=='hybrid' and not has('hybrid',l+' '+body[:300]):return
 city=re.search(region,l,re.I)
 remote=re.search(r'remote.{0,35}\bIndia\b|\bIndia\b.{0,35}remote|all countries|work from anywhere',l,re.I)
 if locations and not city and not any('remote' in x for x in locations):return
 if locations and not city and not remote:return
 if not city and not remote and not has('remote',l):return
 status='Direct' if has(exact,t) else 'Related'
 if not (city or remote):status='Confirm region'
 place=city[0] if city else 'Remote India' if remote and has('india',remote[0]) else 'Worldwide remote' if remote else 'Remote unspecified'
 pay='Unpaid' if has(r'\bunpaid\b|no stipend',body) else 'See listing'
 results[u]=[status,t,place,entry[0],pay,u]
for u in urls:
 s=BeautifulSoup(get(u).decode('utf8','replace'),'html.parser')
 if not s.title:continue
 t=' '.join(s.title.stripped_strings).split('|')[0].strip()
 body=' '.join(s.stripped_strings)
 if 'infopark.in/' in u:body=body.split('Jobs @ Infopark')[-1]
 if 'freshersworld.com/' in u and 'Experienced (' in body:continue
 if not has(r'apply|application|resume|@',body):continue
 consider(t,body[:600]+' '+ ' '.join(re.findall('work from anywhere|all countries',body,re.I)),u,body)
count=0
for f in feeds:
 try:d=json.loads(get(f))
 except ValueError:continue
 for j in d if isinstance(d,list) else d.get('jobs',[]):
  count+=1
  if 'text' in j:t,l,u,body=j['text'],j['categories'].get('location',''),j['hostedUrl'],j['descriptionPlain']
  else:t,l,u,body=j['title'],j['location']['name'],j['absolute_url'],j.get('content','')
  if has(role,t):consider(t,l or '',u,' '.join(re.sub('<[^>]+>',' ',html.unescape(body or '')).split()))
import discover
from urllib.parse import urlencode
if roles:
 for keyword in roles[:10]:
  for area in (locations or ['India'])[:12]:
   discover.specific.append('https://in.linkedin.com/jobs/search/?'+urlencode({'keywords':keyword,'location':'India' if 'remote' in area else area+', India','f_E':'1,2'}))
newlinks,companies=discover.run(get,pool,has,region,exact,role,base)
for link in newlinks:
 item=discover.parse(link)
 if item:
  title,place,body=item
  consider(title,place,link,body)
if '--offline' not in sys.argv:(base/'sources.json').write_text(json.dumps(log,indent=2),encoding='utf8')
print('Employer pages read:',sum(log.get(c) in ['ok','cached'] for c in companies))
rows=sorted(results.values(),key=lambda r:(r[0]!='Direct',r[0]=='Confirm region',r[4],r[1]))
if not rows and '--preferences' in sys.argv:sys.exit(3)
with (base/'jobs.csv').open('w',encoding='utf-8-sig',newline='') as out:
 w=csv.writer(out);w.writerow(['Group','Title','Location','Entry signal','Pay','Link'])
 for row in rows:w.writerow(["'"+v if v.startswith(('=','+','-','@')) else v for v in row])
print(count,'feed records;',len(rows),'shortlisted including review')
for row in rows:print(*row[:3])
from datetime import datetime
esc=html.escape
with (base/'results.html').open('w',encoding='utf8') as out:
 out.write("""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Job discovery | India</title><style>body{margin:4% auto;padding:0 4%;max-width:850px;background:#f1f5f4;color:#173832;font:16px/1.55 system-ui}article{background:white;padding:18px;margin:12px 0;border-radius:12px}a{color:#006753;font-weight:650}small{color:#506661}h1{letter-spacing:-1px}h2{margin-top:30px}</style><small>INDIA / LOCAL PYTHON COLLECTOR</small><h1>Job matches</h1>""")
 out.write('Report generated '+datetime.now().strftime('%d %b %Y %H:%M')+' · '+str(count)+' feed records · '+str(len(companies))+' employer pages targeted · '+str(len(urls)+len(newlinks))+' candidate links from indexes. <a href="jobs.csv">CSV</a><p>Keyword matches only. Verify eligibility, pay and availability on the original page. Worldwide remote includes India unless the employer specifies otherwise.</p>')
 out.write('<p><input type="search" id="filter" placeholder="Filter by city, company or title" style="padding:10px;width:60%"><label> <input type="checkbox" id="paid"> Hide unpaid</label></p>')
 for group in ['Direct','Related','Confirm region']:
  subset=[r for r in rows if r[0]==group]
  out.write(f'<h2>{group} · {len(subset)}</h2>')
  for _,title,place,signal,pay,url in subset:
   out.write(f'<article><small>{esc(urlsplit(url).hostname or "")} · {esc(place)}</small><br><a target="_blank" rel="noopener" href="{esc(url)}">{esc(title)} ↗</a><br>Entry signal · {esc(signal)} &nbsp; / &nbsp; Pay · {esc(pay)}</article>')

 out.write('''<script>const q=document.querySelector('#filter'),p=document.querySelector('#paid');function update(){for(let h of document.querySelectorAll('h2')){let n=0;for(let a=h.nextElementSibling;a&&a.tagName==='ARTICLE';a=a.nextElementSibling){a.hidden=!a.textContent.toLowerCase().includes(q.value.toLowerCase())||(p.checked&&a.textContent.includes('Unpaid'));if(!a.hidden)n++}h.textContent=h.textContent.split(' · ')[0]+' · '+n}}q.oninput=p.onchange=update;</script>''')
