"""Disposable browser smoke test. Uses fake details, a routed fixture and no external applications."""
import tempfile,threading,os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
import website as w

with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
    w.DB=Path(temp)/'test.sqlite'
    w.jobs=w.catalog()[:1]
    w.jobs[0].update(route='Email',recipient='jobs@example.test',expired=False,group='Direct',url='https://example.test/job')
    server=w.ThreadingHTTPServer(('127.0.0.1',0),w.App)
    w.URL='http://127.0.0.1:'+str(server.server_port)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(channel='msedge' if os.name=='nt' else None)
    page=browser.new_page()
    page.set_default_timeout(5000)
    page.on('pageerror',lambda err:print(err))
    page.goto(w.URL+'/profile')
    page.fill('#fullname','Demo Applicant')
    page.fill('#email','demo@example.test')
    page.get_by_text('+ Professional link',exact=True).click()
    page.get_by_label('Label',exact=True).fill('Work samples')
    page.get_by_label('URL',exact=True).fill('https://example.test/sample')
    page.click('#save')
    page.get_by_text('Saved locally',exact=True).wait_for()
    page.reload()
    page.get_by_label('URL',exact=True).wait_for()
    assert page.get_by_label('URL',exact=True).input_value().endswith('/sample')
    page.goto(w.URL)
    page.select_option('#route','Email')
    page.click('[data-draft]')
    page.wait_for_selector('#compose[open]')
    assert page.input_value('#recipient')=='jobs@example.test'
    assert 'Demo Applicant' in page.input_value('#message')
    page.fill('#message','Edited locally')
    page.click('#closeDraft')
    print('PASS email filter and editable local draft')
    page.click('[data-flag=saved]')
    page.click('[data-tab=Saved]')
    page.check('[data-check]')
    page.get_by_text('Verified',exact=True).last.wait_for()
    page.select_option('#pay','only')
    assert page.locator('[data-pick]').count()==int(w.jobs[0]['pay']=='Unpaid')
    page.select_option('#pay','hide')
    assert page.locator('[data-pick]').count()==int(w.jobs[0]['pay']!='Unpaid')
    page.select_option('#pay','')
    page.click('#selectAll')
    assert page.is_checked('[data-pick]')
    page.click('#unpick')
    assert not page.is_checked('[data-pick]')
    page.check('[data-pick]')
    page.click('#prepare')
    page.wait_for_selector('#online a')
    page.click('#reviewNone')
    assert page.evaluate("sessionStorage.picks")=='[]'
    page.click('#reviewAll')
    assert page.is_checked('#online input')
    print('PASS pay filters and bulk selection')
    profile=page.evaluate("async()=>await (await fetch('/personal',{method:'POST',body:'{}'})).json()")
    target=browser.new_page()
    target.route('**/*',lambda r:r.fulfill(content_type='text/html',body="""<form id="job-application"><label>Full name<input></label><label>Email<input type=email></label><label>Work samples<input></label><label>City<input value="Existing"></label><label>I agree<input type=checkbox></label><label>Declaration<input></label><button>Submit</button></form><form>Subscribe to newsletter<label>Email address<input type=email></label></form><script>window.sent=0;document.onsubmit=e=>{e.preventDefault();sent++}</script>"""))
    target.goto('https://example.test/job')
    target.add_script_tag(path=str(w.B/'extension/fields.js'))
    result=target.evaluate("""p=>{
     const u=inspectForm().map(f=>({...f,value:suggest(p,{},f.label)}))
     return inspectForm(u,location.href)
    }""",profile)
    assert len(result)==3,result
    assert target.get_by_label('Full name').input_value()=='Demo Applicant'
    target.get_by_label('Full name').fill('Edited')
    assert target.get_by_label('Full name').input_value()=='Edited'
    assert target.get_by_label('City').input_value()=='Existing'
    assert not target.locator('[type=checkbox]').is_checked()
    assert target.get_by_label('Declaration').input_value()==''
    assert target.evaluate('sent')==0
    target.reload()
    popup=browser.new_page()
    popup.set_default_timeout(4000)
    popup.set_content((w.B/'extension/popup.html').read_text(encoding='utf8').split('<script')[0])
    def execute(source,args,tab):
        page_to_run=page if tab==1 else target
        return page_to_run.evaluate('args=>('+source+')(...args)',args)
    popup.expose_function('executeInTab',execute)
    popup.evaluate("""()=>{window.chrome={
      tabs:{query:async q=>q.active?[{url:'https://example.test/job',id:2}]:[{url:'http://127.0.0.1:8765/batch',id:1}]},
      scripting:{executeScript:async opts=>[{result:await executeInTab(opts.func.toString(),opts.args||[],opts.target.tabId)}]}
    }}""")
    popup.add_script_tag(path=str(w.B/'extension/fields.js'))
    popup.add_script_tag(content=(w.B/'extension/popup.js').read_text(encoding='utf8').replace("location.origin!=='http://127.0.0.1:8765'", "location.origin!=="+json.dumps(w.URL)))
    popup.on('pageerror',lambda err:print(err))
    popup.wait_for_timeout(400)
    print(popup.locator('#status').inner_text())
    popup.wait_for_selector('#fill:enabled')
    assert target.get_by_label('Full name').input_value()==''
    popup.locator('#fields input[type=checkbox]').last.uncheck()
    popup.click('#fill')
    popup.get_by_text('2 of 2 set.',exact=False).wait_for()
    assert target.get_by_label('Full name').input_value()=='Demo Applicant'
    assert target.get_by_label('Work samples').input_value()==''
    assert target.evaluate('sent')==0
    print('PASS popup approval and deselection using mocked Chrome APIs')
    print('PASS profile, custom link, selection, editable form, zero submits')
    browser.close()
    server.shutdown()
