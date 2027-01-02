# Scale test: 3,000 jobs, 4,500 batches, 1,500 items, 1,200 loss reports (about 3 years of data).
# The fake server returns at most 1,000 rows per request, like Supabase.
import os,time
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
XF=os.environ.get('XLSX_FILE','/home/claude/work/xlsxpkg/package/dist/xlsx.full.min.js')
SEED=r'''
(function(){const T=window.__T;const pad=n=>String(n).padStart(4,'0');const day=i=>{const d=new Date(Date.UTC(2024,0,1)+i*86400000);return d.toISOString().slice(0,10)};
T.job_orders.length=0;T.job_batches.length=0;T.items.length=0;T.loss_reports.length=0;
const ST=['PLANNING','RELEASED','IN PROCESS','DONE','TRANSFERRED','CLOSED','CLOSED','CLOSED','CANCELLED'];let bid=1,jo=100000;
for(let i=1;i<=3000;i++){const d=day(Math.floor(i*1095/3000));const st=ST[i%ST.length];const n=1+(i%2);const mix=[];for(let k=0;k<n;k++)mix.push(String(jo++));
 const done=['DONE','TRANSFERRED','CLOSED'].includes(st);
 T.job_orders.push({id:i,job_no:'W-'+pad(i),job_type:i%40===0?'REPACK':'NORMAL',machine:'AUTOPACK 1',plan_date:d,product:'PRODUCT '+(i%120),customer:'CUST '+(i%35),item_code:'WIP'+pad(i%700),pack_item_code:'FG'+pad(i%800),
  batch_qty:500,batches:i%40===0?0:n,total_planned:500*n,jo_mix:i%40===0?[]:mix,jo_pack:[String(jo++)],pack_jobs:1,bulk_packing:false,status:st,date_released:d,date_mixing:done||st==='IN PROCESS'?d:null,
  mixing_output:done?500*n:null,date_packing:done?d:null,packing_output:done?495*n:null,packing_complete:done,date_done:done?d:null,created_at:d+'T01:00:00Z',status_changed_at:d+'T02:00:00Z',qc_result:st==='CLOSED'?'PASS':null});
 if(i%40!==0) mix.forEach((m,k)=>T.job_batches.push({id:bid++,job_id:i,jo_no:m,seq:k+1,mix_kg:done?500:null,mix_date:done?d:null}));}
for(let i=1;i<=1500;i++) T.items.push({code:(i%2?'WIP':'FG')+pad(i),kind:i%2?'WIP':'FG',description:'ITEM DESCRIPTION '+i,active:true});
for(let i=1;i<=1200;i++) T.loss_reports.push({id:1000+i,report_no:'LOSS-'+pad(i),occurred_at:day(i%1095)+'T03:00:00Z',job_id:1+(i%3000),stage:'PACKING',loss_type:'SPILLAGE',material:'POWDER',qty_kg:1.5,uom:'KG',status:['OPEN','CHECKED','CLOSED'][i%3],reporter_name:'Demo'});
})();'''
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()+SEED
def h(route):
    u=route.request.url
    if 'supabase-js' in u: return route.fulfill(status=200,content_type='application/javascript',body=FAKE)
    if 'xlsx' in u and u.endswith('.js'): return route.fulfill(status=200,content_type='application/javascript',body=open(XF,'rb').read())
    rel=u[len(O):].split('?')[0] if u.startswith(O) else ''
    if rel and not rel.endswith('.html') and os.path.isfile(os.path.join(REPO,rel)):
        import mimetypes; return route.fulfill(status=200,content_type=mimetypes.guess_type(rel)[0] or 'application/octet-stream',body=open(os.path.join(REPO,rel),'rb').read())
    if u.startswith(O): return route.fulfill(status=200,content_type='text/html',body=open(os.path.join(REPO,'index.html'),'rb').read())
    return route.abort()
res=[];ok=lambda n,c,i='':res.append(('PASS' if c else 'FAIL',n,i))
with sync_playwright() as p:
    br=p.chromium.launch()
    for w,hh,dev in [(1440,900,'desk'),(390,844,'mob')]:
        ctx=br.new_context(viewport={'width':w,'height':hh},timezone_id='Asia/Kuala_Lumpur',locale='en-GB',accept_downloads=True);ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.clock.set_fixed_time('2026-12-31T10:00:00+08:00')
        t0=time.time();pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_function("typeof S!=='undefined' && S.jobs && S.jobs.length>0 && document.querySelector('#main')",timeout=30000);load=time.time()-t0
        c=pg.evaluate("[S.jobs.length,S.batches.length,S.items.length,S.losses.length]")
        ok(dev+' all rows loaded past the 1,000-row limit',c==[3000,4425,1500,1200],c)
        ok(dev+' first load under 6 s',load<6,round(load,2))
        def timed(js):
            return pg.evaluate("(()=>{const t=performance.now();"+js+";return performance.now()-t})()")
        for name,js,lim in [('jobs tab (All)',"S.tab='jobs';S.filter='ALL';render()",1500),('search',"S.q='PRODUCT 7';renderMainOnly()",800),('dashboard month',"S.q='';S.tab='dash';S.dashMode='month';S.month='2026-06';render()",800),
                            ('dashboard day',"S.dashMode='day';S.day='2026-06-10';render()",800),('wastage',"S.tab='waste';render()",2000),('losses',"S.tab='loss';render()",2000),('item library',"S.tab='items';render()",2000),
                            ('output data 1 year',"outputData('2025-01-01','2025-12-31')",1500),('job detail',"S.tab='jobs';render();openJob(1500)",800),('job form',"closeSheet();openJobForm(S.jobs.find(j=>j.id===1500))",800)]:
            ms=timed(js);pg.wait_for_timeout(100);ok(f'{dev} {name} < {lim} ms',ms<lim,round(ms))
        pg.evaluate("closeSheet();S.tab='dash';S.dashMode='month';S.month='2026-06';render()");pg.wait_for_timeout(200)
        if dev=='desk':
            pg.click('#repO');pg.wait_for_timeout(200);pg.fill('#or_f','2025-01-01');pg.fill('#or_t','2025-12-31');pg.dispatch_event('#or_t','change')
            t0=time.time()
            with pg.expect_download(timeout=30000) as dl: pg.click('#or_x')
            ok('output report Excel for a full year',dl.value.suggested_filename.endswith('.xlsx'),round(time.time()-t0,2))
        ok(dev+' no page errors',not errs,errs[:3])
        ctx.close()
    br.close()
for r in res:print(*r)
