# Up to 3 FG codes per work: one FG code per JOB Packing
import os
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()
OUT=os.path.join(HERE,'out');os.makedirs(OUT,exist_ok=True)
def h(route):
    u=route.request.url
    if 'supabase-js' in u: return route.fulfill(status=200,content_type='application/javascript',body=FAKE)
    rel=u[len(O):].split('?')[0] if u.startswith(O) else ''  # serve repo files (ny2027.js, assets)
    if rel and not rel.endswith('.html') and os.path.isfile(os.path.join(REPO,rel)):
        import mimetypes; return route.fulfill(status=200,content_type=mimetypes.guess_type(rel)[0] or 'application/octet-stream',body=open(os.path.join(REPO,rel),'rb').read())
    if u.startswith(O): return route.fulfill(status=200,content_type='text/html',body=open(os.path.join(REPO,'index.html'),'rb').read())
    return route.abort()
res=[];ok=lambda n,c,i='':res.append(('PASS' if c else 'FAIL',n,i))
with sync_playwright() as p:
    br=p.chromium.launch()
    for w,tag in [(1440,'desk'),(390,'mob')]:
        ctx=br.new_context(viewport={'width':w,'height':900},locale='en-GB',timezone_id='Asia/Kuala_Lumpur');ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_timeout(1500)
        pg.evaluate("openJobForm()");pg.wait_for_timeout(300)
        ok(tag+' one code: no per-JOB select',pg.locator('#j_pack .r_cd').count()==0 and not pg.is_visible('#j_pitem2'))
        pg.fill('#j_product','SOYA PUDDING');pg.fill('#j_customer','HB')
        pg.fill('#j_pitem','FGA1');pg.keyboard.press('Escape')
        pg.click('#j_pcadd');pg.fill('#j_pitem2','FGB2');pg.keyboard.press('Escape');pg.dispatch_event('#j_pitem2','change');pg.wait_for_timeout(150)
        pg.click('#j_pcadd');ok(tag+' add button hides after 3',not pg.is_visible('#j_pcadd'))
        pg.fill('#j_pitem3','FGC3');pg.keyboard.press('Escape');pg.dispatch_event('#j_pitem3','change');pg.wait_for_timeout(150)
        pg.fill('#j_pack .r_cnt','4');pg.dispatch_event('#j_pack .r_cnt','change');pg.wait_for_timeout(150)
        sel=pg.locator('#j_pack .r_cd')
        ok(tag+' select per packing JOB with A/B/C',sel.count()==4 and pg.evaluate("[...document.querySelectorAll('#j_pack .r_cd')[0].options].map(o=>o.text)")==['A · FGA1','B · FGB2','C · FGC3'])
        sel.nth(1).select_option('FGB2');sel.nth(2).select_option('FGB2')
        mx=pg.locator('#j_mix .r_kg').first;mx.fill('500')
        for k in range(4): pg.locator('#j_pack .r_kg').nth(k).fill('125')
        if tag=='mob': pg.locator('#j_pack').scroll_into_view_if_needed();pg.screenshot(path=os.path.join(OUT,'pack_codes_form_mob.png'),full_page=False)
        pg.click('#js');pg.wait_for_timeout(300)
        ok(tag+' unused code blocked','FGC3' in pg.inner_text('#jerr') and 'no JOB Packing' in pg.inner_text('#jerr'),pg.inner_text('#jerr'))
        sel.nth(3).select_option('FGC3')
        pg.click('#js');pg.wait_for_timeout(500)
        r=pg.evaluate("window.__T.job_orders[window.__T.job_orders.length-1]")
        ok(tag+' saved codes per JOB',r.get('pack_codes')==['FGA1','FGB2','FGB2','FGC3'] and r.get('pack_item_code')=='FGA1' and r.get('pack_jobs')==4,(r.get('pack_codes'),r.get('pack_item_code')))
        pg.evaluate("(()=>{const r=window.__T.job_orders[window.__T.job_orders.length-1];r.jo_pack=['8001','8002','8003','8004'];r.jo_mix=['8000'];upsertLocal(r);openJob(r.id)})()");pg.wait_for_timeout(300)
        t=pg.inner_text('.sheet')
        ok(tag+' detail shows code per JOB','JOB-8002 · FGB2' in t and 'JOB-8004 · FGC3' in t,t[t.find('JOB Packing'):][:200])
        ok(tag+' final code lists all',pg.evaluate("finalCode(S.jobs.find(x=>x.jo_pack&&x.jo_pack[0]==='8001'))")=='FGA1, FGB2, FGC3')
        # edit keeps codes
        pg.evaluate("openJobForm(S.jobs.find(x=>x.jo_pack&&x.jo_pack[0]==='8001'))");pg.wait_for_timeout(300)
        ok(tag+' edit restores codes',pg.input_value('#j_pitem')=='FGA1' and pg.input_value('#j_pitem2')=='FGB2' and pg.input_value('#j_pitem3')=='FGC3' and pg.evaluate("[...document.querySelectorAll('#j_pack .r_cd')].map(s=>s.value)")==['FGA1','FGB2','FGB2','FGC3'])
        ok(tag+' no errors',not errs,errs)
        ctx.close()
    br.close()
for r in res:print(*r)
