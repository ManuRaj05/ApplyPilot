const $=id=>document.getElementById(id)
async function start(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
 if(!tab.url?.startsWith('https://'))throw Error('Open the HTTPS employer form first.')
 $('site').textContent=new URL(tab.url).origin
 const local='http://127.0.0.1:8765'
 const tabs=await chrome.tabs.query({url:'http://127.0.0.1/*'})
 const board=tabs.find(t=>t.url.startsWith(local+'/batch'))
 if(!board)throw Error('Keep one ApplyPilot batch tab open with jobs selected.')
 const [{result}]=await chrome.scripting.executeScript({target:{tabId:board.id},func:async()=>{
  if(location.origin!=='http://127.0.0.1:8765')return
  const picks=JSON.parse(sessionStorage.picks||'[]')
  const jobs=(await (await fetch('/state')).json()).rows.filter(j=>picks.includes(j.url)&&!j.day&&!j.expired)
  const profile=await (await fetch('/extension-profile',{method:'POST',body:'{}'})).json()

  return {jobs,profile}
 }})
 if(!result?.jobs.length)throw Error('Select active jobs in the dashboard and open Review selection.')
 const {jobs,profile}=result
 const execute=async args=>(await chrome.scripting.executeScript({target:{tabId:tab.id},func:inspectForm,args}))[0].result
 const special=async changes=>(await chrome.scripting.executeScript({target:{tabId:tab.id},func:specialFields,args:[tab.url,changes]}))[0].result
 const fields=await execute([])
 const extras=await special(null)
 const select=$('job')
 select.add(new Option('Choose the matching application…',''))
 jobs.forEach((j,i)=>select.add(new Option(j.company+' · '+j.title,i)))
 select.onchange=()=>{
  $('fields').replaceChildren()
  const j=jobs[select.value]
  $('fill').disabled=!j||(!fields.length&&!extras.length)
  if(!j)return
  $('warning').textContent=(j.verified?'':'Unverified listing. ')+(new URL(j.url).origin!==new URL(tab.url).origin?'Different domain. ':'')+'Check employer and address before filling. This site may autosave.'
  const changes=[]
  for(const f of fields){
   const line=document.createElement('label'),check=document.createElement('input'),input=document.createElement(f.options?'select':f.multiline?'textarea':'input')
   check.type='checkbox'
   const value=suggest(profile,j,f.label,f.key,tab.url)||''
   if(f.options){
    input.add(new Option('Skip',''))
    for(const o of f.options)input.add(new Option(o,o,false,o.toLowerCase()===value.toLowerCase()))
   }else input.value=value
   check.checked=!!input.value&&!f.replace
   if(f.multiline)input.rows=6
   input.oninput=()=>check.checked=!!input.value
   line.append(check,' '+f.label+(f.replace?' · Replace current '+f.replace+'?':''),input)
   $('fields').append(line)
   changes.push(()=>check.checked&&input.value?{i:f.i,ident:f.ident,label:f.label,replace:f.replace,value:input.value}:null)
  }
  const extraChanges=[]
  for(const f of extras){
   const file=f.key==='pdf'||f.key==='letterPDF'
   if(file&&(!profile[f.key]||!j.url.startsWith(new URL(tab.url).origin+'/')))continue
   let value=profile[f.key]||''
   if(file)value=f.key==='pdf'?(profile.filename||'resume.pdf'):'Everpure-cover-letter.pdf'
   if(f.key==='office')value=JSON.parse(profile.moves||'[]').find(r=>r[0].toLowerCase()==='bengaluru')?.[2]||value
   if(f.key==='degree_type'&&value==='Bachelor of Technology')value="Bachelor's Degree"
   if(f.key==='discipline'&&profile.discipline_fallback&&tab.url.includes('/purestorage/'))value=profile.discipline_fallback
   const line=document.createElement('label'),box=document.createElement('input'),input=document.createElement('input')
   box.type='checkbox';box.dataset.key=f.key;input.value=value;input.readOnly=file
   box.checked=!!value&&!file
   line.append(box,' '+f.label+(file?' · May upload immediately':' · Dropdown'),input)
   if(f.key==='letterPDF'){
    const review=document.createElement('details'),heading=document.createElement('summary')
    heading.textContent='Read cover letter';review.append(heading,profile.letter_ep);line.append(review)
   }
   $('fields').append(line)
   extraChanges.push(()=>box.checked&&input.value?{...f,value:input.value,...(file?{data:profile[f.key]}:{})}:null)
  }
  $('fill').onclick=async()=>{
   $('fill').disabled=true
   try{
    const chosen=changes.map(fn=>fn()).filter(Boolean)
    const additional=extraChanges.map(fn=>fn()).filter(Boolean)
    $('status').textContent='Keep this popup open while fields are filled…'
    const country=additional.filter(c=>c.key==='country')
    const rest=additional.filter(c=>c.key!=='country')
    const done=country.length?await special(country):[]
    done.push(...await execute([chosen,tab.url]))
    if(rest.length)done.push(...await special(rest))
    $('status').textContent=done.length+' of '+(chosen.length+additional.length)+' set. Check all values, verify attachments and submit yourself.'
   }catch{$('status').textContent='Page changed. Reopen the extension.'}
  }
 }
 $('status').textContent=(fields.length||extras.length)?'PDF attachment requires opt-in. Review all dropdowns and complete declarations yourself.':'No supported empty fields. Open the full application page or complete manually.'
 const exact=jobs.findIndex(j=>j.url===tab.url)
 if(exact>=0){select.value=String(exact);select.onchange()}
}
start().catch(e=>$('status').textContent=e.message)
