# Full backup ZIP (admin): tables as JSON + CSV, photos, manifest; monthly reminder banner
import os,zipfile,json
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()+r'''
;(function(){const T=window.__T;T.app_settings=[{key:'wastage_target_pct',value:'1'},{key:'last_backup',value:''}];
T.job_orders[0].qc_photos=['1/a.jpg','1/b.pdf'];T.loss_reports[0].photo_paths=['51/x.jpg'];T.access_log=[{id:1,username:'admin',event:'LOGIN',at:new Date().toISOString()}];})();'''
OUT=os.path.join(HERE,'out');os.makedirs(OUT,exist_ok=True)
def h(route):
    u=route.request.url
    if 'supabase-js' in u: return route.fulfill(status=200,content_type='application/javascript',body=FAKE)
    rel=u[len(O):].split('?')[0] if u.startswith(O) else ''
    if rel and not rel.endswith('.html') and os.path.isfile(os.path.join(REPO,rel)):
        import mimetypes; return route.fulfill(status=200,content_type=mimetypes.guess_type(rel)[0] or 'application/octet-stream',body=open(os.path.join(REPO,rel),'rb').read())
    if u.startswith(O): return route.fulfill(status=200,content_type='text/html',body=open(os.path.join(REPO,'index.html'),'rb').read())
    return route.abort()
res=[];ok=lambda n,c,i='':res.append(('PASS' if c else 'FAIL',n,i))
with sync_playwright() as p:
    br=p.chromium.launch();ctx=br.new_context(viewport={'width':1440,'height':900},timezone_id='Asia/Kuala_Lumpur',accept_downloads=True);ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.clock.set_fixed_time('2027-03-10T10:00:00+08:00');pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_timeout(1500)
    ok('admin sees monthly backup reminder on Jobs',pg.is_visible('#bkDue') and 'Monthly backup is due' in pg.inner_text('#bkDue'))
    with pg.expect_download(timeout=30000) as dl: pg.click('#bkNow')
    pg.wait_for_timeout(500)
    f=os.path.join(OUT,'backup.zip');dl.value.save_as(f)
    ok('file name',dl.value.suggested_filename=='GFB_Production_backup_2027-03-10.zip',dl.value.suggested_filename)
    z=zipfile.ZipFile(f);names=z.namelist();ok('zip opens and passes CRC check',z.testzip() is None)
    man=json.loads(z.read('manifest.json'))
    T=pg.evaluate("Object.fromEntries(Object.entries(window.__T).map(([k,v])=>[k,v.length]))")
    ok('every table exported with all rows',all(man['tables'].get(k)==T.get(k,0) for k in ['job_orders','job_batches','loss_reports','items','machines','app_users','access_log']),(man['tables'],T))
    ok('JSON and CSV per table','tables/job_orders.json' in names and 'tables/job_orders.csv' in names and len(json.loads(z.read('tables/job_orders.json')))==T['job_orders'])
    ok('photos and PDFs included',man['files']==3 and 'files/qc-photos/1/a.jpg' in names and 'files/loss-photos/51/x.jpg' in names,(man['files'],[n for n in names if n.startswith('files/')]))
    ok('README inside','README.txt' in names and b'do not email' in z.read('README.txt'))
    ok('status shows result','\u2713' in pg.inner_text('#bk_s'),pg.inner_text('#bk_s'))
    pg.evaluate("closeSheet();render()");pg.wait_for_timeout(200)
    ok('reminder gone after backup',not pg.is_visible('#bkDue'))
    ok('last backup saved',pg.evaluate("window.__T.app_settings.find(x=>x.key==='last_backup').value").startswith('2027-03-10'))
    pg.evaluate("S.tab='more';render()");pg.wait_for_timeout(600)
    ok('More shows last backup date','10/03/2027' in pg.inner_text('#bkLast'),pg.inner_text('#bkLast') if pg.query_selector('#bkLast') else None)
    pg.evaluate("S.cfg.last_backup='';S.me.role='supervisor';S.tab='jobs';render()");pg.wait_for_timeout(200)
    ok('no reminder for non-admin',not pg.is_visible('#bkDue'))
    ok('no errors',not errs,errs)
    br.close()
for r in res:print(*r)
