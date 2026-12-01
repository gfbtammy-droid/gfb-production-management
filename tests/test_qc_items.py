import os
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()
JSB=os.environ.get('JSBARCODE_FILE')
def h(route):
    u=route.request.url
    if 'supabase-js' in u: return route.fulfill(status=200,content_type='application/javascript',body=FAKE)
    if 'jsbarcode' in u:
        if JSB and os.path.isfile(JSB): return route.fulfill(status=200,content_type='application/javascript',body=open(JSB,'rb').read())
        return route.continue_()
    if u.startswith(O): return route.fulfill(status=200,content_type='text/html',body=open(os.path.join(REPO,'index.html'),'rb').read())
    return route.abort()
res=[];ok=lambda n,c,i='':res.append(('PASS' if c else 'FAIL',n,i))
W=os.environ.get('TEST_FILES','/home/claude/work')
with sync_playwright() as p:
    br=p.chromium.launch()
    for w,tag in [(1440,'desk'),(390,'mob')]:
        ctx=br.new_context(viewport={'width':w,'height':900},locale='en-GB',timezone_id='Asia/Kuala_Lumpur');ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_timeout(1500)
        # QC photos
        pg.evaluate("doAction(S.jobs.find(j=>j.id===5),'qc')");pg.wait_for_timeout(400)
        pg.set_input_files('#f_p',[os.path.join(W,'qc_big.jpg'),os.path.join(W,'coa.pdf')]);pg.click('#fsb');pg.wait_for_timeout(1500)
        up=pg.evaluate("window.__UP||[]");qp=pg.evaluate("__T.job_orders.find(j=>j.id===5).qc_photos||[]")
        ok(tag+' QC upload photo + pdf',len(up)==2 and up[0]['type']=='image/jpeg' and up[1]['type']=='application/pdf' and len(qp)==2,(up,qp))
        pg.wait_for_timeout(500);ok(tag+' job shows QC photos',pg.locator('#qcph .qct').count()==2)
        if tag=='mob': pg.screenshot(path=os.path.join(HERE,'out','qc_photos_mob.png'),full_page=False)
        pg.evaluate("doAction(S.jobs.find(j=>j.id===5),'qc')");pg.wait_for_timeout(600)
        ok(tag+' QC form lists existing',pg.locator('#f_p_ex .qct').count()==2)
        pg.locator('#f_p_ex [data-rmq]').first.click();pg.wait_for_timeout(300);pg.click('#fsb');pg.wait_for_timeout(800)
        ok(tag+' QC remove photo',len(pg.evaluate("__T.job_orders.find(j=>j.id===5).qc_photos"))==1 and len(pg.evaluate("window.__RM||[]"))==1)
        pg.evaluate("closeSheet()")
        # Item library
        pg.evaluate("S.tab='items';render()");pg.wait_for_timeout(1500)
        ok(tag+' library lists items','FG0102' in pg.inner_text('#main') and 'WIP0021' in pg.inner_text('#main'))
        ok(tag+' barcode drawn',pg.evaluate("document.querySelector('svg[data-bc] rect, svg[data-bc] g')!==null"))
        if tag=='desk':
            pg.screenshot(path=os.path.join(HERE,'out','item_library_desk.png'))
            pg.set_input_files('#iimp',os.path.join(W,'items.csv'));pg.wait_for_timeout(800)
            codes=pg.evaluate("S.items.map(x=>x.code)");ok('CSV import',('WIP0400' in codes) and ('FGOEM0200' in codes),codes)
            fg=pg.evaluate("S.items.find(x=>x.code==='FGOEM0200')");ok('CSV quoted comma + barcode',fg and fg['description']=='VANILLA SOFT SERVE 1KG, 10 PCS' and fg['barcode']=='9556000111222',fg)
            pg.click('#iadd');pg.wait_for_timeout(300);pg.fill('#f_c','fg0999');pg.select_option('#f_k','FG');pg.fill('#f_d','test item');pg.fill('#f_b','9556789012347');pg.click('#fsb');pg.wait_for_timeout(500)
            ok('duplicate barcode blocked','FG0102' in pg.inner_text('#ferr'))
            pg.fill('#f_b','');pg.click('#fsb');pg.wait_for_timeout(500);ok('add item',pg.evaluate("!!S.items.find(x=>x.code==='FG0999' && x.description==='TEST ITEM')"))
            # job search by barcode + form hint
            pg.evaluate("Object.assign(S.jobs.find(j=>j.id===1),{pack_item_code:'FG0102'});S.tab='jobs';S.filter='ALL';render()");pg.wait_for_timeout(300)
            pg.fill('input[type=search]','9556789012347');pg.wait_for_timeout(400)
            ok('jobs search by barcode',pg.evaluate("document.querySelectorAll('tr[data-id]').length")==1)
            pg.evaluate("openJobForm()");pg.wait_for_timeout(300);pg.fill('#j_item','wip0021');pg.dispatch_event('#j_item','input');pg.wait_for_timeout(100)
            ok('form shows library description','BELGIUM CHOCOLATE' in pg.inner_text('#j_item_h'))
            pg.fill('#j_pitem','FGX');pg.dispatch_event('#j_pitem','input');ok('form warns unknown code','not in the Item Code Library' in pg.inner_text('#j_pitem_h'))
            pg.fill('#j_product','NEW PRODUCT');pg.fill('#j_customer','HB');pg.dispatch_event('#j_pitem','input');pg.click('#j_pitem_h [data-addlib]');pg.wait_for_timeout(500)
            x=pg.evaluate("S.items.find(i=>i.code==='FGX')");ok('add to library from job form',x and x['kind']=='FG' and x['description']=='NEW PRODUCT',x)
            ok('hint turns to tick','✓' in pg.inner_text('#j_pitem_h'))
            pg.fill('#j_item','WIPNEW9');pg.fill('#j_mix .r_kg >> nth=0','100');pg.click('#js');pg.wait_for_timeout(800)
            x=pg.evaluate("S.items.find(i=>i.code==='WIPNEW9')");ok('new code added on job save',x and x['kind']=='WIP',x)
        ok(tag+' no errors',not errs,errs)
        ctx.close()
    br.close()
for r in res:print(*r)
