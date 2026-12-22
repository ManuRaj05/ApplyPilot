// Ordinary inputs are filled without clicks or form actions.
function inspectForm(updates, expected){
 if(expected && location.href!==expected)throw Error('Page changed')
 const result=[]
 const controls=document.querySelectorAll('input,textarea,select')
 const eligible=new Set()
 for(const form of document.querySelectorAll('form,[role=form]')){
  const text=[form.id,form.className,form.getAttribute('action'),form.innerText,...Array.from(form.querySelectorAll('input,textarea'),x=>x.name)].join(' ')
  if(form.querySelector('input[type=password]')||/newsletter|subscribe|sign[ -]?in|log[ -]?in|register account|reset password|search jobs/i.test(text))continue
  const job=/job.?application|career.?application|apply (now|for|to)|applicant|application.form|submit application|cover.?letter|résumé|resume|curriculum vitae/i.test(text)
  const contact=form.querySelector('textarea')&&form.querySelector('input[type=file]')&&form.querySelector('input[type=tel]')
  if((job||contact)&&form.querySelectorAll('input:not([type=hidden]),textarea,select').length>=3)eligible.add(form)
 }
 controls.forEach((el,i)=>{
  if(!eligible.has(el.closest('form,[role=form]')))return
  if(location.hostname==='hindutone.com' && !el.closest('form')?.querySelector('#cf-name'))return
  if(location.hostname==='hindutone.com' && !['cf-name','cf-email','cf-reason','cf-country','cf-phone','cf-subject','cf-article','cf-message'].includes(el.id))return
  const noticeDefault=location.hostname==='careers.kubenine.com'&&el.name==='notice_period'&&el.type==='select-one'&&!!el.value
  if(!/^(text|email|url|tel|number|textarea|select-one|date|month)$/.test(el.type) ||
   el.matches(':disabled,[readonly],[aria-hidden=true]') || el.matches('[role=combobox]') || (!noticeDefault && el.value && !(el.options && /^(select|choose|please select|--)/i.test(el.selectedOptions[0]?.text.trim()))) || !el.getClientRects().length ||
   !el.checkVisibility({opacityProperty:true,visibilityProperty:true}))return
  const label=(el.labels?.[0]?.innerText || el.getAttribute('aria-label') || el.placeholder || el.name || el.id || '').trim().slice(0,200)
  if(!label || /consent|agree|certif|declar|attest|confirm|privacy|signature|acknowledg|permission|accurate|disability|gender|veteran|race|ethnic|password|captcha|ssn|aadhaar|otp|opt.in|accept|terms|background check/i.test(label+' '+el.name))return
  if(!updates){result.push({i,label,ident:el.id,replace:noticeDefault?el.selectedOptions[0].text:'',multiline:el.type==='textarea',key:el.name||el.id,options:el.options?[...el.options].filter(o=>!o.disabled&&o.value).map(o=>o.text.trim()):null});return}
  const change=updates.find(x=>(x.ident?x.ident===el.id:x.i===i)&&x.label===label)
  if(!change?.value || (noticeDefault && change.replace!==el.selectedOptions[0].text))return
  const value=el.options?[...el.options].find(o=>!o.disabled&&o.text.trim()===change.value)?.value:change.value
  if(!value)return
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),'value').set.call(el,value)
  for(const event of ['input','change'])el.dispatchEvent(new Event(event,{bubbles:true}))
  if(el.value===value||(el.type==='tel'&&/\d/.test(value)&&el.value.replace(/\D/g,'')===value.replace(/\D/g,'')))result.push(i)
 })
 return result
}
function suggest(p,job,label,key,site){
 const norm=s=>s.toLowerCase().replace(/[_*?:.-]+/g,' ').replace(/\s+/g,' ').trim()
 const q=norm(label).replace(/ \(optional\)$/,''), rows=k=>JSON.parse(p[k]||'[]')
 const memory=rows('answers').filter(([company,question])=>norm(question)===q)
 const answer=memory.find(([c])=>c&&norm(c)===norm(job.company))||memory.find(([c])=>!c)
 if(answer)return answer[2]
 if(/^(are you willing to work from (the )?office|willing to work onsite)( in .+)?$/.test(q)){
  const target=q.split(' in ')[1]||norm(job.place)
  return rows('moves').find(([city])=>norm(city)===target)?.[2]
 }
 const url=new URL(site||job.url||'https://example.invalid')
 const notice=p.notice_period==='0'?'Immediate':p.notice_period?p.notice_period+' days':''
 if(url.hostname==='careers.kubenine.com'){
  if(q==='current ctc')return p.current_ctc
  if(q==='experience')return p.experience
 }
 if(url.hostname==='cogfocus.com'&&url.pathname.includes('cloud-devops-engineer-intern')){
  const field={name:'fullname',email:'email',phone:'mobile',current_location:'location',experience_years:'experience',linkedin_url:'linkedin',portfolio_url:'portfolio',cover_letter:'letter_cog'}[key]
  if(field)return p[field]|| (field==='portfolio'?p.github:'')
  if(key==='notice_period')return notice
 }
 if(url.hostname==='hindutone.com'&&job.url.includes('devops-intern')){
  if(q==='message')return p.letter_hindu
  if(q==='subject')return 'Application for DevOps Intern – Students and Graduates'
  if(q==='article url')return job.url
  if(q==='reason for contact')return 'Other'
 }
 if(url.hostname==='job-boards.greenhouse.io'){
  if(url.pathname==='/hackerrank/jobs/7461142'){
   if(q.startsWith('please describe your customer facing experience'))return p.answer_hr
   if(q.startsWith('what are your salary expectations')&&p.expected_ctc)return 'INR '+p.expected_ctc+' per month'
   if(q==='when are you available to start')return notice
  }
  if(q==='who is your current (or most recent) employer')return p.previous
  if(q==='what is your current (or most recent) title')return p.previous_title
 }
 const map={fullname:'your name|full name|name|candidate name|full legal name|fullname',first_name:'first name|given name|firstname',last_name:'last name|surname|family name|lastname',email:'email|email address|e mail|personal email',mobile:'phone|phone number|mobile number|mobile|contact number|mobile number 10 digits',location:'city|current city|current location',country:'country|country of residence',college:'college|university|school|college name|college or university',degree:'degree|qualification',discipline:'discipline|major|field of study',cgpa:'cgpa',graduation_year:'graduation year|year of graduation|year of passing',previous:'previous employer|most recent employer',previous_title:'previous job title|most recent title',linkedin:'linkedin( profile)?( url| link)?',github:'github( profile)?( url| link)?',portfolio:'portfolio( url| link)?|personal website',experience:'(total |relevant )?(work )?experience in years|years of (relevant )?experience',current_ctc:'current ctc in lpa|current ctc \\(in lpa\\)',expected_ctc:'expected monthly salary in inr',skills:'skills|key skills',current_student:'are you currently (a student|attending college)',india_auth:'are you (legally )?authorized to work in india',sponsor:'do you (require|need) visa sponsorship in india'}
 if(/^notice period( in days)?$/.test(q))return p.notice_period==='0'&&!q.endsWith('days')?'Immediate':p.notice_period
 if(/^(are you (willing|open) to relocate|willing to relocate)( to .+)?$/.test(q)){
  const target=q.split('relocate to ')[1]||norm(job.place)
  return rows('moves').find(([city])=>norm(city)===target)?.[1]||(/^(Yes|No)$/.test(p.relocate)?p.relocate:'')
 }
 for(const [key,pattern] of Object.entries(map))if(new RegExp('^('+pattern+')$').test(q))return p[key]
 return rows('links').find(([name])=>norm(name)===q)?.[1]
}

// Restrict custom widgets and hidden file inputs to known application forms.
async function specialFields(expected, changes){
 if(location.href!==expected)return []
 const site=location.origin+location.pathname
 const greenhouse=site.startsWith('https://job-boards.greenhouse.io/')
 const configs={
  'https://careers.kubenine.com/jobs/apply/47157073749643768816/':'form:has(input[name=fullname]) input[name=resume]',
  'https://cogfocus.com/careers/cloud-devops-engineer-intern/':'form#careerApplicationForm input[name=resume]',
  'https://hindutone.com/contact-us/':'form:has(#cf-name) #cf-file'
 }
 const fields=[]
 let file=document.querySelector(greenhouse?'#application-form input#resume':configs[site]||'input:not(input)')
 if(!file){
  const candidates=[...document.querySelectorAll('form input[type=file]')].filter(el=>{
   const form=el.form
   const title=[el.name,el.id,el.getAttribute('aria-label'),el.labels?.[0]?.innerText].join(' ')
   return form&&!form.querySelector('input[type=password]')&&!/subscribe|newsletter|sign in/i.test(form.innerText)&&
     /resume|résumé|\bcv\b|curriculum vitae/i.test(title)&&!/cover.?letter/i.test(title)&&
     /applicant|apply|job.?application|cover.?letter/i.test(form.innerText+' '+form.id)&&
     (!el.accept||/pdf/i.test(el.accept))
  })
  if(candidates.length===1)file=candidates[0]
 }
 if(file?.type==='file'&&!file.files.length&&!file.disabled)fields.push({key:'pdf',label:'Attach saved résumé PDF',el:file})
 if(site==='https://job-boards.greenhouse.io/purestorage/jobs/8476128'){
  const cover=document.querySelector('#application-form input[type=file]#cover_letter')
  if(cover&&!cover.files.length&&!cover.disabled)fields.push({key:'letterPDF',label:'Attach saved Everpure cover letter',el:cover})
 }
 const known={
  country:['country',/^country/i],
  'candidate-location':['location',/^location \(city\)/i],
  'school--0':['college',/^school/i],
  'degree--0':['degree_type',/^degree/i],
  'discipline--0':['discipline',/^discipline/i],
  question_62061785:['office',/Bengaluru office/i],
  question_62061781:['travel',/traveling onsite/i],
  question_62261986:['current_student',/currently attending college/i],
  question_71598732:['worked_ep',/previously worked for Everpure/i],
  question_71598739:['india_auth',/authorized to work/i],
  question_71598740:['sponsor',/require sponsorship/i]
 }
 if(greenhouse)for(const el of document.querySelectorAll('#application-form input[role=combobox]')){
  const rule=known[el.id],label=el.labels?.[0]?.innerText?.trim()||el.getAttribute('aria-label')||''
  const control=el.closest('.select__control')
  if(!rule||!rule[1].test(label)||!control||el.disabled||el.value||control.querySelector('.select__single-value')||!el.getClientRects().length)continue
  if(rule[0]==='worked_ep'&&!location.pathname.startsWith('/purestorage/'))continue
  if(['india_auth','sponsor'].includes(rule[0])&&!/\bindia\b/i.test(document.body.innerText.slice(0,1200)))continue
  fields.push({key:rule[0],label,el})
 }
 if(!changes)return fields.map(({key,label})=>({key,label}))
 const wait=ms=>new Promise(r=>setTimeout(r,ms)),done=[]
 for(const {key,label,el} of fields.reverse()){
  const c=changes.find(x=>x.key===key&&x.label===label)
  if(!c?.value||!el.isConnected||location.href!==expected)continue
  try{
   if(key==='pdf'||key==='letterPDF'){
    if(el.files.length||!c.data?.startsWith('JVBER'))continue
    const bytes=Uint8Array.from(atob(c.data),x=>x.charCodeAt(0))
    const data=new DataTransfer()
    data.items.add(new File([bytes],c.value,{type:'application/pdf'}))
    el.files=data.files
    for(const type of ['input','change'])el.dispatchEvent(new Event(type,{bubbles:true}))
    await wait(250)
    if(el.files[0]?.size===bytes.length)done.push(key)
    continue
   }
   const control=el.closest('.select__control')
   if(control.querySelector('.select__single-value'))continue
   for(const type of ['mousedown','mouseup']){
    el.dispatchEvent(new MouseEvent(type,{bubbles:true,cancelable:true,button:0,buttons:type==='mousedown'?1:0,view:window}))
    await wait(80)
   }
   if(['country','location','college','degree_type','discipline'].includes(key)){
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,c.value)
    el.dispatchEvent(new Event('input',{bubbles:true}))
   }
   for(let i=0;i<18;i++){
    await wait(120)
    const menu=document.getElementById(el.getAttribute('aria-controls'))||control.parentElement.querySelector('.select__menu-list')
    if(!menu||menu.getAttribute('role')!=='listbox')continue
    const opts=[...menu.querySelectorAll('[role=option]')].filter(o=>o.getClientRects().length&&!o.closest('button,a')&&o.getAttribute('aria-disabled')!=='true')
    const text=o=>o.innerText.trim().replace(/\s+/g,' ')
    const match=opts.find(o=>text(o).toLowerCase()===c.value.toLowerCase()||
     (key==='country'&&c.value==='India'&&/^India\s*\(?\+?91\)?$/i.test(text(o)))||
     (key==='location'&&text(o).startsWith(c.value+',')&&text(o).includes('India')))
    if(!match)continue
    const choice=text(match)
    match.click()
    await wait(160)
    const selected=control.querySelector('.select__single-value')
    if(selected&&(selected.innerText.trim()===choice||(key==='country'&&selected.querySelector('.iti__in')&&selected.innerText.trim()==='+91')))done.push(key)
    break
   }
   el.blur()
  }catch{el.blur()}
 }
 return done
}
