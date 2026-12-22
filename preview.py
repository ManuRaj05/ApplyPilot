"""Offline application preview. Only recognized, non-hidden application fields are copied."""
import re,io,json
from pathlib import Path
from bs4 import BeautifulSoup
BASE=Path(__file__).resolve().parent
def schema(data):
 s=BeautifulSoup(data,'html.parser')
 form=next(f for f in s.select('form') if f.select_one('[name="resume"]'))
 fields=[]
 for el in form.select('input,select,textarea'):
  kind=el.get('type',el.name)
  if kind in ('hidden','submit','button'):continue
  name=el.get('name','')
  label=form.find('label',attrs={'for':el.get('id')})
  fields.append(dict(name=name,label=label.get_text(' ',strip=True) if label else name.replace('_',' ').title(),type=kind,
    attrs={k:v for k,v in el.attrs.items() if k in ('maxlength','placeholder','min','max','step','accept','pattern','required')},
    options=[[o.get('value',''),o.get_text(strip=True)] for o in el.select('option')]))
 return fields
def extract_profile(data):
 from pypdf import PdfReader
 if len(data)>1500000 or not data.startswith(b'%PDF'):raise ValueError()
 pdf=PdfReader(io.BytesIO(data))
 if len(pdf.pages)>25:raise ValueError()
 t='\n'.join(p.extract_text() or '' for p in pdf.pages)
 lines=[x.strip() for x in t.splitlines() if x.strip()]
 if not lines:raise ValueError()
 values={}
 if re.fullmatch(r"[A-Za-z.'-]+(?: +[A-Za-z.'-]+){1,6}",lines[0]) and not re.search('resume|curriculum|developer|engineer',lines[0],re.I):values['fullname']=' '.join(lines[0].split())
 emails=set(re.findall(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',t[:800]))
 if len(emails)==1:values['email']=emails.pop()
 numbers=set(re.findall(r'(?<![\d])(?:\+91[ -]?)?([6-9]\d{4}[ -]?\d{5})(?!\d)',t[:500]))
 if len(numbers)==1:values['mobile']=re.sub(r'\D','',numbers.pop())
 years=set(re.findall(r'(?i)\b(?:b\.?tech|m\.?tech|bachelor|b\.?e\.|bca|mca)\b[^\n]{0,180}?(?:20\d{2}\s*[-–—]\s*|graduat\w*\s*)(20\d{2})',t))
 if len(years)==1:values['graduation_year']=years.pop()
 return values
