"""Bounded public directory discovery. Never submits forms."""
from datetime import date
from urllib.parse import urljoin
import json, re, sys
from bs4 import BeautifulSoup
def soup(u):
 return BeautifulSoup(get(u).decode('utf8','replace'),'html.parser')
def directory(u):
 s=soup(u)
 for a in s.select('a[href]'):
  v=urljoin(u,a['href']).split('?')[0].rstrip('/')
  if re.fullmatch(r'https://www.ycombinator.com/companies/[a-z0-9-]+',v):yield v
def employer(u):
 s=soup(u)
 return {urljoin(u,a['href']) for a in s.select('a[href]') if re.fullmatch('/companies/[a-z0-9-]+/jobs/[a-zA-Z0-9_-]+',a['href']) and has(role,a['href'])}
def search(u):
 s=soup(u)
 found=set()
 for card in s.select('.base-search-card'):
  a=card.select_one('a[href*="/jobs/view/"]')
  title=card.select_one('h3')
  loc=card.select_one('.job-search-card__location')
  if not (a and title and loc):continue
  t=title.get_text(strip=True)
  if not has(exact,t) or not has('intern|fresher|trainee|junior|entry.level|graduate',t):continue
  if not has(region,loc.text) and loc.text.strip()!='India':continue
  v=a['href'].split('?')[0]
  if re.match(r'https://in.linkedin.com/jobs/view/',v):found.add(v)
 for a in s.select('a[href*="/detail/"]'):
  if not has(exact,a.text):continue
  v=urljoin(u,a['href']).split('?')[0]
  if v.startswith('https://www.internshala.com/') and has(region+'|work-from-home|remote',v):found.add(v)
 return found
extra=['https://in.linkedin.com/jobs/'+q+'-jobs' for q in 'devops-engineer-intern devops-internship devops-trainee devops-fresher junior-devops-engineer devops-engineer-fresher remote-devops-intern cloud-devops-intern aws-devops-intern devops-engineering-intern forward-deployment-engineer-intern forward-deployed-engineering-intern fde-intern ai-forward-deployed-engineer-intern forward-deployed-engineer'.split()]
extra+=['https://in.linkedin.com/jobs/'+r+'-jobs-'+l for l in ['bengaluru','hyderabad','chennai','kochi'] for r in ['devops-trainee','devops-engineer-intern','devops-fresher']]
more_queries=['https://in.linkedin.com/jobs/'+q+'-jobs' for q in 'devops-intern-remote remote-devops-internship devops-intern-work-from-home devops-engineer-trainee devops-apprentice devops-engineer-entry-level devops-intern-india devops-internship-india platform-engineering-intern devops-intern-bangalore devops-intern-hyderabad cloud-engineer-intern cloud-intern site-reliability-engineer-intern aws-intern ai-engineer-intern deployment-engineer-intern ai-forward-deployed-engineer ai-deployment-intern forward-deployed-intern applied-ai-engineer-intern ai-intern'.split()]
more_queries+=['https://www.internshala.com/internships/'+q+'/' for q in ['devops-internship-in-'+city for city in ['bangalore','chennai','hyderabad','kochi','kerala','tamil-nadu']]+['keywords-aws%20devops','keywords-fde','keywords-forward','keywords-devops%20engineer','keywords-devops%20intern','keywords-deployment']]
specific=['https://in.linkedin.com/jobs/search/?keywords='+q+'&location=India&f_WT=2&f_E=1%2C2' for q in ['DevOps%20Intern','Forward%20Deployed%20Engineer','DevOps%20Trainee','DevOps%20Engineer']]
specific+=['https://in.linkedin.com/jobs/'+q+'-jobs-'+l for q in ['devops-internship','forward-deployed-engineer','platform-engineering-intern','cloud-engineer-intern','junior-devops-engineer'] for l in ['bengaluru','hyderabad','chennai']]
specific+=['https://www.internshala.com/internships/keywords-'+q+'/' for q in ['devops/page-2','aws','kubernetes','docker','forward-deployed-engineer','dev%20ops']]

def board_links():
 from xml.etree import ElementTree as ET
 url='https://www.carrerlift.in/sitemap.xml'
 try:doc=ET.fromstring(get(url))
 except ET.ParseError:return set()
 return {a.text for a in doc.iter() if a.tag.endswith('loc') and a.text and
         a.text.startswith('https://www.carrerlift.in/jobs/') and
         has(exact,a.text) and has(region+'|remote',a.text) and
         has(r'\b(intern|internship|fresher|trainee|graduate|entry-level)\b',a.text)}

seen=set()
def board_job(s):
 for el in s.select('script[type="application/ld+json"]'):
  try:j=json.loads(el.string)
  except (ValueError,TypeError):continue
  if not isinstance(j,dict) or j.get('@type')!='JobPosting':continue
  if (j.get('validThrough') or '')[:10]<date.today().isoformat():return
  t=j.get('title','')
  if not has(exact,t) or has('software development intern',t):return
  name=j.get('hiringOrganization',{}).get('name','')
  addr=(j.get('jobLocation') or {}).get('address',{})
  if addr.get('addressCountry')=='IN':loc=addr.get('addressLocality','')
  elif (j.get('applicantLocationRequirements') or {}).get('name')=='India':loc='Remote India'
  else:return
  dest=next((a['href'] for a in s.select('a[href]') if 'apply' in a.text.lower()),'')
  if dest.startswith(('https://docs.google.com/forms/','https://internshala.com/internship/')):
   target=' '.join(soup(dest).stripped_strings)
   if not target or has('no longer accepting|window is now closed|application closed|expired',target):return
  elif not re.fullmatch(r'mailto:[^ @:/?]+@[^ ?/]+[.][a-zA-Z]+',dest.split('?')[0]):return
  key=(name.casefold(),loc.casefold(),'devops' if has('dev.?ops',t) else 'fde')
  if key in seen:return
  seen.add(key)
  return t+' at '+name,loc,html_to_text(j.get('description',''))

def html_to_text(t):
 return BeautifulSoup(t,'html.parser').get_text(' ',strip=True)

def discover():
 dirs=['https://www.ycombinator.com/'+x for x in ['companies/location/india','jobs/role/devops/india','companies/industry/devops/india','jobs/role/engineering/india','companies/location/bangalore','companies/location/hyderabad','companies/location/chennai']]
 companies=sorted(set(c for d in dirs for c in directory(d)))
 careers=[u+'/jobs' for u in companies]
 locations=['','-bengaluru','-hyderabad','-chennai','-kochi','-kerala','-coimbatore','-tamil-nadu']
 searchurls=['https://in.linkedin.com/jobs/'+r+'-jobs'+l for l in locations for r in ['devops-intern','forward-deployed-engineer-intern']]
 searchurls+=['https://www.internshala.com/'+p+'/' for p in ('internships/keywords-devops','jobs/fresher-jobs/keywords-devops','internships/work-from-home-devops-internships','internships/keywords-forward-deployed','internships/devops-internship','jobs/fresher-jobs/keywords-forward-deployed')]
 links=set().union(*pool(search,sorted(set(searchurls+extra+more_queries+specific))))
 print(len(links),'search links',len(careers),'employer pages',flush=True)
 links.update(*pool(employer,careers))
 if '--offline' not in sys.argv:(base/'employers.txt').write_text('\n'.join(careers),encoding='utf8')
 links.update(sorted(board_links()))
 pool(get,sorted(links))
 return sorted(links),careers

def run(fetch,parallel,match,area,dev,types,folder):
 global get,pool,has,region,exact,role,base
 get,pool,has,region,exact,role,base=fetch,parallel,match,area,dev,types,folder
 return discover()

def parse(url):
 s=soup(url)
 if not s.title:return
 if url.startswith('https://www.carrerlift.in/jobs/'):return board_job(s)
 text=' '.join(s.stripped_strings)
 if has('no longer accepting|applications closed|position has been filled',text[:4500]):return
 if 'ycombinator.com/' in url:
  if has('us citizen/visa only|remote .us.|experience [1-9]',text[:950]):return
  loc=re.search(r'• ([^•]{1,180}) Job type',text)
  if loc:return s.title.text.split('|')[0],loc[1],text[350:]
  return
 node=s.select_one('.show-more-less-html__markup, .internship_details')
 if not node:return
 body=' '.join(node.stripped_strings)
 if has(r'(?<![–0-9-])[2-9][+]?[ ]+years? (?:of )?experience',body):return
 title=s.title.text.split(' — ')[0].split('| LinkedIn')[0].strip()
 loc=s.title.text.split(' — ')[-1].split('|')[0]
 for el in s.select('script[type="application/ld+json"]'):
  try:j=json.loads(el.string)
  except (TypeError,ValueError):continue
  if not isinstance(j,dict) or j.get('@type')!='JobPosting':continue
  if j.get('validThrough') and j['validThrough'][:10]<date.today().isoformat():return
  places=j.get('jobLocation') or []
  if isinstance(places,dict):places=[places]
  indian=[p.get('address',{}) for p in places if isinstance(p,dict) and isinstance(p.get('address'),dict) and p['address'].get('addressCountry') in ['IN','India']]
  if places and not indian:return
  if indian:
   loc=' '.join(str(a.get('addressLocality') or '')+' '+str(a.get('addressRegion') or '') for a in indian).strip()+' India'
   if j.get('jobLocationType')=='TELECOMMUTE':loc='Remote India'
  if 'internshala.com' in url:
   title=j.get('title',title)+' at '+str((j.get('hiringOrganization') or {}).get('name',''))
 if loc.strip()=='India' and has('work mode: remote|work from home',body):loc='Remote India'
 if not has('intern|trainee|fresher|new grad',title) and not has('freshers|no experience',body):return
 return title,loc,body
