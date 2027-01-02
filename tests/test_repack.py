# Repack / rework job: packing only, no JOB Mixing; item code + name to repack required
import os
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()
os.makedirs(os.path.join(HERE,'out'),exist_ok=True)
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
        ctx=br.new_context(viewport={'width':w,'height':900},locale='en-GB',timezone_id='Asia/Kuala_Lumpur');ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)+' '+(e.stack or '')[:300]))
        pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_timeout(1500)
        pg.evaluate("openJobForm()");pg.wait_for_timeout(300)
        ok(tag+' normal: repack box hidden',not pg.is_visible('#j_rpw') and pg.is_visible('#j_mix'))
        ok(tag+' machine list unchanged + repack line',pg.evaluate("[...document.querySelectorAll('#j_machine option')].map(o=>o.value)")==['AUTOPACK 1','REPACK / REWORK'])
        pg.select_option('#j_machine','REPACK / REWORK');pg.wait_for_timeout(100);ok(tag+' picking repack line switches job type',pg.input_value('#j_type')=='REPACK')
        pg.select_option('#j_type','NORMAL');pg.select_option('#j_machine','AUTOPACK 1');pg.select_option('#j_type','REPACK');pg.wait_for_timeout(150)
        ok(tag+' repack type picks repack line',pg.input_value('#j_machine')=='REPACK / REWORK')
        ok(tag+' repack: mixing hidden, repack box shown',pg.is_visible('#j_rpw') and not pg.is_visible('#j_mixw') and not pg.is_visible('#j_itw') and pg.is_visible('#j_pack'))
        pg.fill('#j_customer','DEMO CAFE');pg.fill('#j_product','OLD STOCK REPACK')
        pg.click('#js');pg.wait_for_timeout(200)
        ok(tag+' needs item code to repack','Item code to repack' in pg.inner_text('#jerr'))
        pg.click('#j_src');pg.fill('#j_src','fg01');pg.wait_for_timeout(150)
        pg.click('#j_src + .cpk .cpk-i');pg.wait_for_timeout(200)
        ok(tag+' pick fills code + name + product',pg.input_value('#j_src')=='FG0102' and pg.input_value('#j_srcn')=='BELGIUM CHOCOLATE 1KG X 10' and pg.input_value('#j_product')=='OLD STOCK REPACK',(pg.input_value('#j_src'),pg.input_value('#j_srcn')))
        pg.click('#js');pg.wait_for_timeout(200)
        ok(tag+' needs qty','Quantity to repack' in pg.inner_text('#jerr'))
        pg.fill('#j_rqty','250');pg.click('#j_pitem');pg.fill('#j_pitem','FG0102');pg.keyboard.press('Escape')
        if tag=='mob': pg.screenshot(path=os.path.join(HERE,'out','repack_form_mob.png'),full_page=True)
        pg.click('#js');pg.wait_for_timeout(500)
        r=pg.evaluate("window.__T.job_orders[window.__T.job_orders.length-1]")
        ok(tag+' saved as repack',r.get('job_type')=='REPACK' and r.get('src_item_code')=='FG0102' and r.get('src_item_name')=='BELGIUM CHOCOLATE 1KG X 10' and r.get('product')=='OLD STOCK REPACK' and r.get('batches')==0 and r.get('machine')=='REPACK / REWORK' and r.get('batch_qty')==250 and r.get('total_planned')==250 and 'jo_mix' not in r and r.get('bulk_packing')==False and r.get('pack_item_code')=='FG0102' and r.get('pack_jobs')==1,r)
        # fake server: emulate trigger
        pg.evaluate("(()=>{const r=window.__T.job_orders[window.__T.job_orders.length-1];Object.assign(r,{jo_mix:[],jo_pack:['30001'],status:'IN PROCESS'});upsertLocal(r);openJob(r.id)})()");pg.wait_for_timeout(300)
        txt=pg.inner_text('.sheet')
        ok(tag+' detail shows repack item, no JOB Mixing','Item code to repack' in txt and 'FG0102' in txt and 'JOB Mixing' not in txt and 'Repack input' in txt,txt[:400])
        ok(tag+' action label',pg.locator('[data-act=mix]').inner_text()=='Record repack input')
        if tag=='mob': pg.screenshot(path=os.path.join(HERE,'out','repack_detail_mob.png'),full_page=True)
        pg.evaluate("closeSheet();S.f='ALL';render()");pg.wait_for_timeout(300)
        ok(tag+' list shows REPACK tag','REPACK' in pg.inner_text('#app'))
        if tag=='desk': pg.screenshot(path=os.path.join(HERE,'out','repack_list_desk.png'))
        ok(tag+' no errors',not errs,errs)
        ctx.close()
    br.close()
for r in res:print(*r)
