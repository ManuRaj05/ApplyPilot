"""Local profile data protected for the current Windows account."""
import ctypes as ct,json,re,base64
from ctypes import wintypes as wt
from decimal import Decimal
class Blob(ct.Structure):
 _fields_=[('size',wt.DWORD),('ptr',ct.c_void_p)]
def crypt(data,protect):
 import os
 if os.name!='nt':
  from cryptography.fernet import Fernet
  from pathlib import Path
  path=Path(__file__).with_name('.profile.key')
  if protect and not path.exists():
   with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as key:key.write(Fernet.generate_key())
  box=Fernet(path.read_bytes())
  return box.encrypt(data) if protect else box.decrypt(data)
 buf=ct.create_string_buffer(data)
 src=Blob(len(data),ct.addressof(buf));dst=Blob()
 fn=ct.windll.crypt32.CryptProtectData if protect else ct.windll.crypt32.CryptUnprotectData
 if not fn(ct.byref(src),None,None,None,None,1,ct.byref(dst)):raise ct.WinError()
 try:return ct.string_at(dst.ptr,dst.size)
 finally:ct.windll.kernel32.LocalFree(ct.c_void_p(dst.ptr))
def load(c):
 c.execute('CREATE TABLE IF NOT EXISTS personal (id INTEGER PRIMARY KEY, payload BLOB NOT NULL)')
 row=c.execute('SELECT payload FROM personal WHERE id=1').fetchone()
 return json.loads(crypt(row[0],False)) if row else {}
def save(c,obj):
 allowed='links moves answers education employment provider employment_type discipline_fallback training letter_kube letter_cog letter_hindu letter_hr letter_ep answer_hr country previous previous_title jobtype previous_start previous_end current_student office travel india_auth sponsor worked_ep customer discipline degree_type first_name last_name fullname email mobile graduation_year notice_period current_ctc expected_ctc experience internship location relocate availability authorization college degree cgpa linkedin github portfolio skills roles regions workmode pdf filename'.split()
 if not isinstance(obj,dict) or set(obj)-set(allowed):raise ValueError()
 obj={k:v.strip() for k,v in obj.items() if isinstance(v,str) and v.strip()}
 for k,v in obj.items():
  if k!='pdf' and len(v)>(50000 if k in ('links','moves','answers','education','employment') else 3000):raise ValueError()
  if k=='mobile' and not re.fullmatch('[0-9]{10}',v):raise ValueError()
  if k=='graduation_year' and not re.fullmatch('[0-9]{4}',v):raise ValueError()
  if k=='notice_period' and v not in ('0','15','30','45','60','90'):raise ValueError()
  if k in ('current_ctc','expected_ctc','experience','internship','cgpa') and (not re.fullmatch(r'[0-9]{1,5}(?:\.[0-9]{1,2})?',v) or Decimal(v)<0):raise ValueError()
  if k=='pdf':
   raw=base64.b64decode(v,validate=True)
   if len(raw)>1500000 or not raw.startswith(b'%PDF'):raise ValueError()
 c.execute('CREATE TABLE IF NOT EXISTS personal (id INTEGER PRIMARY KEY, payload BLOB NOT NULL)')
 if obj:c.execute('INSERT OR REPLACE INTO personal VALUES(1,?)',(crypt(json.dumps(obj).encode(),True),))
 else:c.execute('DELETE FROM personal')
 return obj
def autofill(profile):
 return {k:profile[k] for k in ('fullname','email','mobile','graduation_year','notice_period','current_ctc','experience') if profile.get(k)}
