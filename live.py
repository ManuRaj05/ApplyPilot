"""Read-only live forms: no navigation or network after loading, no submission path."""
from urllib.parse import parse_qs
import sys,base64,hashlib,json,threading,re,time
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'edge_lib'))
from playwright.sync_api import sync_playwright
SITES={
 'kube':('KubeNine','DevOps Engineer Intern','https://careers.kubenine.com/jobs/apply/47157073749643768816/','form:has(input[name=fullname])','Devops Engineer Intern'),
 'cog':('CogFocus','Cloud & DevOps Engineer Intern · unpaid','https://cogfocus.com/careers/cloud-devops-engineer-intern/','form#careerApplicationForm','Cloud & DevOps'),
 'mh':('MHTECHIN','Junior Cloud & DevOps Engineer','https://careers.mhtechin.com/index.php/jobs/junior-cloud-devops-engineer/','form#awsm-application-form','Junior Cloud'),
 'hindu':('HinduTone','DevOps Intern · designated contact form','https://hindutone.com/contact-us/','form:has(#cf-name)','Contact HinduTone'),
 'hr':('HackerRank','Forward Deployed Engineer · form test only','https://job-boards.greenhouse.io/hackerrank/jobs/7461142','#application-form','Forward Deployed Engineer'),
 'ep':('Everpure','DevOps Engineer · form test only','https://job-boards.greenhouse.io/purestorage/jobs/8476128','#application-form','Devops Engineer')
}
MAP={
 'kube':dict(zip('fullname email mobile graduation_year resume notice_period current_ctc experience'.split(),'fullname email mobile graduation_year pdf notice_period current_ctc experience'.split())),
 'cog':dict(name='fullname',email='email',phone='mobile',current_location='location',experience_years='years',linkedin_url='linkedin',portfolio_url='portfolio',notice_period='notice',resume='pdf'),
 'mh':dict(awsm_applicant_name='fullname',awsm_applicant_email='email',awsm_applicant_phone='mobile',awsm_file='pdf'),
 'hindu':{'cf-name':'fullname','cf-email':'email','cf-phone':'mobile','cf-reason':'reason','cf-subject':'subject','cf-file':'pdf'}
}
for site in ('hr','ep'):
 MAP[site]=dict(first_name='first_name',last_name='last_name',email='email',phone='mobile',resume='pdf')
MAP['hr'].update(question_62061791='linkedin',question_62061790='notice',question_62061789='salary')
MAP['ep'].update(question_71598733='linkedin')
expected={'linkedin':'linkedin','salary':'salary expectations','notice':'available to start|notice[ _]period'}
import textwrap
def letter_pdf(text):
 lines=[line for p in text.splitlines() for line in (textwrap.wrap(p,85) or [''])]
 if len(lines)>43:raise ValueError('Long letter')
 stream='BT /F1 11 Tf 54 765 Td 16 TL\n'
 for line in lines:
  stream+='<' + line.encode('cp1252','replace').hex() + '> Tj T*\n'
 stream+='ET'
 objects=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Count 1 /Kids [3 0 R] >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 828] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
 doc='%PDF-1.4\n';offsets=[]
 for i,obj in enumerate(objects,1):
  offsets.append(len(doc));doc+=f'{i} 0 obj\n{obj}\nendobj\n'
 pos=len(doc)
 doc+='xref\n0 6\n0000000000 65535 f \n'+''.join(f'{x:010d} 00000 n \n' for x in offsets)
 return (doc+f'trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n{pos}\n%%EOF\n').encode()
MAP['hr'].update(country='country',question_62061782='answer_hr',question_62061785='office',question_62061781='travel',question_62261986='current_student')
MAP['ep'].update({'country':'country','candidate-location':'location','cover_letter':'letter_ep','school--0':'college','degree--0':'degree_type','discipline--0':'discipline','question_71598732':'worked_ep','question_71598734':'previous','question_71598735':'previous_title','question_71598736':'source','question_71598739':'india_auth','question_71598740':'sponsor'})
MAP['cog']['cover_letter']='letter_cog'
MAP['hindu'].update({'cf-article':'article','cf-country':'country','cf-message':'letter_hindu'})
expected.update(answer_hr='customer-facing',office='Bengaluru office',travel='traveling onsite',current_student='attending college',worked_ep='previously worked for Everpure',previous='most recent.*employer',previous_title='most recent.*title',source='hear about this job',india_auth='authorized to work',sponsor='sponsorship')
def offline_choices(route,menus):
 u=urlsplit(route.request.url)
 if route.request.method!='GET':return False
 path='/v1/boards/purestorage/education/'
 data=None
 if u.hostname=='boards.greenhouse.io' and u.path.startswith(path):
  name=u.path[len(path):]
  menu=menus.get(name)
  if menu:
   term=parse_qs(u.query).get('term',[''])[0].casefold()
   rows=[x for x in menu['items'] if term in x['text'].casefold()]
   data=dict(items=rows,meta=dict(total_count=len(rows),per_page=100))
 if u.hostname=='api-geocode-earth-proxy.greenhouse.io' and u.path=='/v1/autocomplete':
  term=parse_qs(u.query).get('text',[''])[0].casefold()
  data=menus.get('cities',{}).get(term)
 if data is None:return False
 route.fulfill(status=200,json=data,headers={'access-control-allow-origin':'https://job-boards.greenhouse.io','access-control-allow-credentials':'true'})
 return True
def pick_option(p,ctrl,v,field):
 ctrl.click(timeout=1400)
 if field in ('college','location','discipline','degree_type','country'):ctrl.fill(v)
 p.wait_for_timeout(750)
 opts=p.locator('.select__option:visible')
 for i,t in enumerate(opts.all_inner_texts()):
  t=' '.join(t.split())
  if t.casefold()==v.casefold() or (field=='country' and re.fullmatch(re.escape(v)+r'\s*\(?\+?91\)?',t)) or (field=='location' and t.startswith(v+',') and 'India' in t):
   opts.nth(i).click(timeout=1300)
   return t
 ctrl.press('Escape')
 return None
def chosen(ctrl,text):
 if text=='India +91':
  return ctrl.evaluate('''e=>{const n=e.closest('.select__control')?.querySelector('.select__single-value');return n?.innerText.trim()==='+91' && !!n.querySelector('.iti__in')}''')
 return ctrl.evaluate("""(e,t)=>{let n=e;for(let i=0;i<5&&n;i++,n=n.parentElement){if((n.innerText||'').split('\\n').map(x=>x.trim()).includes(t))return true}return false}""",text)

def values(profile):
 d=dict(profile,source='Company careers board on Greenhouse')
 if d.get('notice_period'):d['notice']='Immediate' if d['notice_period']=='0' else d['notice_period']+' days'
 if d.get('expected_ctc'):d['salary']='INR '+d['expected_ctc']+' per month'
 if d.get('experience'):d['years']=d['experience']+' years (excluding internships)'
 d.update(reason='Other',subject='Application for DevOps Intern – Students and Graduates')
 return d
def inventory(form):
 return form.locator('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea').evaluate_all("""els=>els.map((e,i)=>({
 i,key:e.name||e.id,ident:e.id,kind:e.type,visible:!!e.getClientRects().length,
 label:[...(e.labels||[])].map(l=>l.innerText).join(' ').trim()||e.getAttribute('aria-label')||e.name||e.id,
 req:e.required||e.getAttribute('aria-required')==='true',disabled:e.disabled||e.readOnly
 }))""")
stop_review=threading.Event()
opened=[]
def supported(url):
 if url=='https://hindutone.com/careers/devops-intern-hyderabad/':return 'hindu'
 return next((k for k,v in SITES.items() if v[2]==url),None)
def test(browser,key,profile,keep=None):
 company,title,url,selector,marker=SITES[key]
 result=dict(company=company,title=title,fields=[],status='Loading',attempts=None,network=None)
 ctx=browser.new_context(service_workers='block',accept_downloads=False)
 locked=False;sent=[];blocked=[]
 menus={}
 if key=='ep':
  menus=json.loads((ROOT/'education.json').read_text())
  if (ROOT/'menu-cache.bin').exists():
   import personal
   menus.update(json.loads(personal.crypt((ROOT/'menu-cache.bin').read_bytes(),False)))
 def guard(route):
  r=route.request
  if not locked and r.method=='GET' and (r.url.startswith('https://'+urlsplit(url).netloc+'/') or (key in ('hr','ep') and r.url.startswith('https://job-boards.cdn.greenhouse.io/') and r.resource_type in ['script','stylesheet','font','fetch'])) and r.resource_type in ['document','stylesheet','script','font','image','fetch']:
   sent.append(r.method);return route.continue_()
  if locked and key=='ep' and offline_choices(route,menus):return
  if locked:blocked.append(r.resource_type)
  return route.abort()
 try:
  ctx.route('**/*',guard)
  ctx.route_web_socket('**/*',lambda ws:ws.close())
  p=ctx.new_page();p.set_default_timeout(2500)
  p.add_init_script("""window.attempts=0;window.addEventListener('submit',e=>{e.preventDefault();e.stopImmediatePropagation();window.attempts++},true);HTMLFormElement.prototype.submit=HTMLFormElement.prototype.requestSubmit=function(){window.attempts++};""")
  resp=p.goto(url,wait_until='domcontentloaded',timeout=25000)
  if not resp or not resp.ok or p.url!=url or marker.lower() not in p.title().lower():
   result['status']='Blocked or changed page · skipped';return result
  form=p.locator(selector)
  form.wait_for(state='attached',timeout=6000)
  if key in ('hr','ep'):
   try:p.wait_for_load_state('load',timeout=12000)
   except Exception:pass
  p.wait_for_timeout(1400)
  locked=True;ctx.set_offline(True);before=len(sent)
  if p.evaluate('navigator.onLine') or p.url!=url or form.count()!=1:raise ValueError()
  form.evaluate("""f=>{f.querySelectorAll('[type=submit],button:not([type])').forEach(b=>b.disabled=true)}""")
  d=values(profile)
  if key=='ep':
   schools=menus.get('schools',{}).get('items',[])
   if d.get('college') and len(schools)==menus.get('schools',{}).get('meta',{}).get('total_count') and not any(x['text'].casefold()==d['college'].casefold() for x in schools):
    d['college']='Other'
   if d.get('degree_type')=='Bachelor of Technology':d['degree_type']="Bachelor's Degree"
   if d.get('discipline')=='Information Technology' and d.get('discipline_fallback'):d['discipline']=d['discipline_fallback']
  if key=='hindu':d['article']='https://hindutone.com/careers/devops-intern-hyderabad/'
  if key=='ep' and 'india' not in p.locator('body').inner_text()[:1200].lower():
   d.pop('india_auth',None);d.pop('sponsor',None)
  controls=form.locator('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea')
  checks=[]
  initial=inventory(form)
  for item in initial:
   k=item['ident'] if key in ('hr','ep','hindu') else item['key']
   if not k or k=='cf-website' or (not item['visible'] and item['kind']!='file'):continue
   label=' '.join(item['label'].replace('_',' ').split())[:95] or k
   if k=='resume':label='Résumé PDF'
   elif k=='cover_letter':label='Cover letter'
   valkey=MAP[key].get(k)
   row={'label':label,'status':'Review','required':item['req']}
   result['fields'].append(row)
   if item['kind'] in ('radio','checkbox') or item['disabled'] or not valkey or not d.get(valkey):continue
   if valkey in expected and not re.search(expected[valkey],label,re.I):continue
   ctrl=controls.nth(item['i']);v=d[valkey]
   if item['ident']:ctrl=form.locator('[id="'+item['ident']+'"]')
   elif item['key']:ctrl=form.locator('[name="'+item['key']+'"]')
   try:
    if ctrl.evaluate('e=>e.id||e.name')!=(item['ident'] or item['key']):continue
    if ctrl.get_attribute('role')=='combobox':
     text=pick_option(p,ctrl,v,valkey)
     if text:
      if valkey in ('college','discipline','degree_type'):row['label']+=' · '+text
      checks.append((ctrl,text,'selected',row))
     continue
    if valkey=='letter_ep' and item['kind']=='file':
     buf=letter_pdf(v)
     ctrl.set_input_files(dict(name='Cover-letter.pdf',buffer=buf,mimeType='application/pdf'))
     v=hashlib.sha256(buf).hexdigest()
    elif valkey=='pdf' and item['kind']=='file':
     buf=base64.b64decode(v,validate=True)
     ctrl.set_input_files(dict(name=profile.get('filename','resume.pdf'),buffer=buf,mimeType='application/pdf'))
     v=hashlib.sha256(buf).hexdigest()
    elif item['kind']=='select-one':ctrl.select_option(value=v)
    elif item['kind'] in ('text','number','email','tel','url','textarea') and valkey!='pdf':
     if ctrl.input_value().strip():continue
     ctrl.fill(v)
    else:continue
    checks.append((ctrl,v,valkey,row))
   except Exception:row['status']='Check control'
  p.wait_for_timeout(900)
  for ctrl,v,field,row in checks:
   if field=='article' and not ctrl.is_visible():continue
   try:
    if field=='selected':
     row['status']='Matched' if chosen(ctrl,v) else 'Check selection'
     continue
    if field in ('pdf','letter_ep'):
     actual=ctrl.evaluate('async e=>e.files.length===1?Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await e.files[0].arrayBuffer()))).map(b=>b.toString(16).padStart(2,"0")).join(""):""')
    else:actual=ctrl.input_value()
    if field=='mobile':
     actual=re.sub(r'\D','',actual)
     if key in ('hr','ep') and profile.get('country')=='India' and actual=='91'+v:actual=v
    ok=actual==v and ctrl.evaluate("e=>e.validity.valid && e.getAttribute('aria-invalid')!=='true'")
    row['status']=('Draft' if field.startswith(('letter_','answer_')) else 'Matched') if ok else 'Check value'
   except Exception:row['status']='Check control'
  if key=='ep':
   original={i['ident'] for i in initial}
   for item in inventory(form):
    if item['ident'] and item['ident'] not in original and item['visible']:
     result['fields'].append(dict(label=item['label'][:95],required=item['req'],status='Review'))
  result.update(attempts=p.evaluate('window.attempts'),network=len(sent)-before,blocked=len(blocked),status='Checked')
  if result['attempts'] or result['network'] or p.url!=url:result['status']='Stopped · check safeguards'
 except Exception as exc:result['status']='Could not verify form · '+type(exc).__name__
 finally:
  if keep is not None and result['status']=='Checked' and not p.is_closed():
   try:
    p.evaluate("""() => {
      const n=document.createElement('div')
      n.textContent='ApplyPilot   •   Offline review   •   Submission disabled   •   Close this window when done'
      n.style.cssText='position:fixed;bottom:0;inset-inline:0;padding:8px;background:#113f39;color:white;text-align:center;font:14px system-ui;z-index:2147483647;pointer-events:none'
      document.body.append(n)
      document.title='[Review] '+document.title
      document.querySelectorAll('form button[type=submit],form input[type=submit]').forEach(b=>b.disabled=true)
    }""")
    form.scroll_into_view_if_needed(timeout=1800)
   except Exception:pass
   keep.append((p,company))
   opened.append(company)
  else:ctx.close()
 return result
report=ROOT/'live-report.json'
lock=threading.Lock()
def read():
 try:return json.loads(report.read_text(encoding='utf8'))
 except Exception:return {'results':[]}
last=read()
def store():
 tmp=report.with_suffix('.tmp')
 tmp.write_text(json.dumps(last,indent=2),encoding='utf8');tmp.replace(report)
def start(ids,profile,visible=False,limit=1):
 global last
 if not isinstance(ids,list) or not ids or len(ids)>len(SITES) or any(k not in SITES for k in ids) or len(set(ids))!=len(ids):return False
 if not lock.acquire(False):return False
 stop_review.clear();opened.clear()
 last={'date':time.strftime('%Y-%m-%d %H:%M'),'total':len(ids),'results':[]}
 def work():
  try:
   with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge' if __import__('os').name=='nt' else None,headless=not visible)
    keep=[]
    def tick():
     keep[:]=[(p,n) for p,n in keep if not p.is_closed()]
     opened[:]=[n for p,n in keep]
     if keep:
      try:keep[-1][0].wait_for_timeout(400)
      except Exception:time.sleep(.1)
    for k in ids:
     while len(keep)>=limit and not stop_review.is_set() and browser.is_connected():tick()
     if stop_review.is_set() or not browser.is_connected():break
     last['results'].append(test(browser,k,profile,keep if visible else None));store()
    while keep and not stop_review.is_set() and browser.is_connected():tick()
    browser.close()
  except Exception as exc:last['error']=type(exc).__name__
  finally:
   try:store()
   finally:opened.clear();lock.release()
 threading.Thread(target=work,daemon=True).start()
 return True
