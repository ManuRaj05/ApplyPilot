"""Classify application instructions from locally collected markup."""
import re
from urllib.parse import unquote

ADDRESS = re.compile(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}')
def detect(page):
    if page is None:
        return 'Check source', ''
    for form in page.select('form'):
        if form.select_one('input[type=password]'):
            continue
        if form.select_one('input[type=file]') and re.search('resume|résumé|applicant|apply|application|cover letter',str(form),re.I):
            return 'Direct apply',''
    for a in page.select('a[href^="mailto:"]'):
        addr=unquote(a['href'][7:].split('?')[0]).strip()
        if ADDRESS.fullmatch(addr) and re.search(r'apply|application|résumé|resume',a.get_text(' ',strip=True),re.I):
            return 'Email',addr
    text=' '.join((page.select_one('article,main') or page).stripped_strings)
    for m in ADDRESS.finditer(text):
        before=text[max(0,m.start()-130):m.start()]
        if re.search(r'(send|share|submit|mail).{0,65}(application|resume|résumé|\bcv\b)|apply (by|via|at|to)|how to apply',before,re.I) or re.match(r'(careers?|jobs|apply|recruitment)@',m[0],re.I):
            return 'Email',m[0]
    if re.search(r'\b(sign in|log ?in|register)\b',text,re.I) and (page.select_one('input[type=password]') or re.search(r'login / register|sign in to apply|login to apply',text,re.I)):
        return 'Login',''
    if re.search(r'i agree & apply|apply for (this )?(job|position)',text,re.I) or page.select_one('a[href*="/apply/"]'):
        return 'Direct apply',''
    return 'Check source',''
