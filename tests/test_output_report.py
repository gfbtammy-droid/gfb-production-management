# Output report: Excel (Summary / Mixing / Packing sheets) and PDF print layout, daily + monthly
import os, openpyxl
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));REPO=os.path.dirname(HERE);O='https://demo.local/p/'
FAKE=open(os.path.join(HERE,'fake-supabase.js')).read()
XF=os.environ.get('XLSX_FILE','/home/claude/work/xlsxpkg/package/dist/xlsx.full.min.js')
OUT=os.path.join(HERE,'out');os.makedirs(OUT,exist_ok=True)
def h(route):
    u=route.request.url
    if 'supabase-js' in u: return route.fulfill(status=200,content_type='application/javascript',body=FAKE)
    if 'xlsx' in u and u.endswith('.js'): return route.fulfill(status=200,content_type='application/javascript',body=open(XF,'rb').read())
    if u.startswith(O): return route.fulfill(status=200,content_type='text/html',body=open(os.path.join(REPO,'index.html'),'rb').read())
    return route.abort()
res=[];ok=lambda n,c,i='':res.append(('PASS' if c else 'FAIL',n,i))
with sync_playwright() as p:
    br=p.chromium.launch()
    ctx=br.new_context(viewport={'width':1440,'height':900},locale='en-GB',timezone_id='Asia/Kuala_Lumpur',accept_downloads=True);ctx.route('**/*',h);pg=ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('gfbp_lang','en')");pg.goto(O);pg.wait_for_timeout(1500)
    # a repack job packed today, and a bulk job, to cover all types
    pg.evaluate("""(()=>{const d=today();const b={...S.jobs[0]};
      S.jobs.push({...b,id:901,job_no:'W-9901',job_type:'REPACK',src_item_code:'FG0102',src_item_name:'OLD PACK',jo_mix:[],jo_pack:['7001'],batches:0,item_code:null,pack_item_code:'FG0102',bulk_packing:false,mixing_output:200,date_mixing:d,packing_output:195,date_packing:d,packing_complete:true,status:'DONE'});
      S.dashMode='month';S.month=d.slice(0,7);S.tab='dash';render();})()""");pg.wait_for_timeout(400)
    ok('buttons on dashboard',pg.is_visible('#repX') and pg.is_visible('#repP'))
    m=pg.evaluate("S.month")
    exp=pg.evaluate("""(()=>{const R=outputData('month',S.month);let mixed=0,mixN=0,out=0,outN=0;monthDays(S.month).forEach(d=>{const s=dayStats(d);mixed+=s.mixed;mixN+=s.mixN;out+=s.out;outN+=s.outJobs.length});
       return {mix:R.mix.length,pack:R.pack.length,mixKg:R.mix.reduce((a,x)=>a+x.kg,0),packKg:R.pack.reduce((a,x)=>a+x.kg,0),dMix:mixed,dMixN:mixN,dOut:out,dOutN:outN,mixN:R.mix.reduce((a,x)=>a+x.n,0),repackInMix:R.mix.some(x=>x.j.id===901),repackInPack:R.pack.some(x=>x.j.id===901)}})()""")
    ok('report totals match dashboard daily figures',abs(exp['mixKg']-exp['dMix'])<1e-6 and abs(exp['packKg']-exp['dOut'])<1e-6 and exp['mixN']==exp['dMixN'] and exp['pack']==exp['dOutN'],exp)
    ok('repack: not in mixing, in packing',not exp['repackInMix'] and exp['repackInPack'])
    ok('has data to test',exp['mix']>0 and exp['pack']>1,exp)
    with pg.expect_download() as dl: pg.click('#repX')
    f=os.path.join(OUT,'output_month.xlsx');dl.value.save_as(f)
    ok('file name',dl.value.suggested_filename==f'GFB_Output_{m}.xlsx',dl.value.suggested_filename)
    wb=openpyxl.load_workbook(f);ok('sheets',wb.sheetnames==['Summary','Mixing','Packing'],wb.sheetnames)
    mx=wb['Mixing'];ok('mixing header',[c.value for c in mx[4]][:9]==['Date','JOB Mixing (batch no.)','Project','Product','WIP Code','Customer','Machine / Line','Batches','Mixed (KG)'])
    tr=4+exp['mix']+1
    ok('mixing total formula',mx[f'A{tr}'].value=='TOTAL' and mx[f'I{tr}'].value==f'=SUM(I5:I{tr-1})',(mx[f'A{tr}'].value,mx[f'I{tr}'].value))
    ok('mixing date is a real date',mx['A5'].is_date and mx['A5'].number_format=='dd/mm/yyyy',(mx['A5'].value,mx['A5'].number_format))
    ok('mixing kg sum',abs(sum(mx[f'I{r}'].value for r in range(5,tr))-exp['mixKg'])<1e-6)
    pk=wb['Packing'];ptr=4+exp['pack']+1
    ok('packing total formula',pk[f'J{ptr}'].value==f'=SUM(J5:J{ptr-1})')
    rows=[[c.value for c in r] for r in pk.iter_rows(min_row=5,max_row=ptr-1)]
    rp=[r for r in rows if r[1]=='W-9901']
    ok('repack row in packing',rp and rp[0][2]=='Repack / Rework' and rp[0][4]=='FG0102' and 'From FG0102 OLD PACK' in (rp[0][10] or '') and rp[0][9]==195,rp)
    sm=wb['Summary'];ok('summary formulas',str(sm['B5'].value).startswith('=SUMIFS(Mixing!$I$5:') and str(sm['E5'].value).startswith('=COUNTIFS(Packing!$A$5:'),(sm['B5'].value,sm['E5'].value))
    nd=sm.max_row-5;ok('summary one row per day + total',sm.cell(sm.max_row,1).value=='TOTAL' and nd==pg.evaluate("monthDays(S.month).length"),nd)
    # daily mode
    pg.evaluate("S.dashMode='day';S.day=today();render()");pg.wait_for_timeout(300)
    with pg.expect_download() as dl2: pg.click('#repX')
    f2=os.path.join(OUT,'output_day.xlsx');dl2.value.save_as(f2);wb2=openpyxl.load_workbook(f2)
    ok('daily: two sheets, named by date',wb2.sheetnames==['Mixing','Packing'] and dl2.value.suggested_filename==f"GFB_Output_{pg.evaluate('today()')}.xlsx",(wb2.sheetnames,dl2.value.suggested_filename))
    # PDF layout
    pg.evaluate("window.print=()=>{};S.dashMode='month';render()");pg.wait_for_timeout(200);pg.click('#repP');pg.wait_for_timeout(300)
    txt=pg.inner_text('#printDoc') if pg.evaluate("!!document.getElementById('printDoc')") else ''
    ok('pdf sections',all(k in pg.evaluate("document.getElementById('printDoc').textContent") for k in ['Production Output Report','Summary by day','Mixing','Packing','TOTAL']))
    pg.emulate_media(media='print');pg.pdf(path=os.path.join(OUT,'output_month.pdf'),format='A4',landscape=True,print_background=True,prefer_css_page_size=True)
    pg.evaluate("document.body.classList.remove('printing')");pg.emulate_media(media='screen')
    ok('no errors',not errs,errs)
    # phone: buttons present
    pg.set_viewport_size({'width':390,'height':844});pg.evaluate("render()");pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT,'output_btns_mob.png'))
    ok('phone buttons visible',pg.is_visible('#repX') and pg.is_visible('#repP'))
    br.close()
for r in res:print(*r)
