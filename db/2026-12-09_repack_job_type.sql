-- Repack / rework jobs: packing only, no mixing JOBs
alter table public.job_orders
  add column if not exists job_type text not null default 'NORMAL',
  add column if not exists src_item_code text,
  add column if not exists src_item_name text;
alter table public.job_orders drop constraint if exists job_orders_job_type_check;
alter table public.job_orders add constraint job_orders_job_type_check check (job_type in ('NORMAL','REPACK'));
alter table public.job_orders drop constraint if exists job_orders_batches_check;
alter table public.job_orders add constraint job_orders_batches_check check (batches between 0 and 99 and (batches >= 1 or job_type = 'REPACK'));

do $$
declare d text;
begin
  d := pg_get_functiondef('public.job_guard'::regproc);
  -- 1. normalise repack rows right after the batch_plan block
  d := replace(d, $o$  if tg_op = 'INSERT' then
    if not public.has_perm('job_create')$o$, $n$  if new.job_type = 'REPACK' then
    new.src_item_code := nullif(upper(trim(coalesce(new.src_item_code,''))),'');
    new.src_item_name := nullif(upper(trim(coalesce(new.src_item_name,''))),'');
    if new.src_item_code is null or new.src_item_name is null then
      raise exception 'Job repack perlu kod item dan nama item yang hendak dibungkus semula. / A repack job needs the item code and item name to repack.';
    end if;
    if coalesce(new.batch_qty,0) <= 0 then raise exception 'Isi kuantiti (KG) untuk repack. / Enter the quantity (KG) to repack.'; end if;
    new.jo_mix := '{}'; new.batches := 0; new.batch_plan := null; new.bulk_packing := false;
  else
    new.job_type := 'NORMAL';
  end if;

  if tg_op = 'INSERT' then
    if not public.has_perm('job_create')$n$);
  -- 2. insert: total for repack = qty to repack
  d := replace(d, $o$    perform public.check_jos(null, new.jo_mix, new.jo_pack);$o$, $n$    if new.job_type = 'REPACK' then new.total_planned := new.batch_qty; end if;
    perform public.check_jos(null, new.jo_mix, new.jo_pack);$n$);
  -- 3. new fields need plan-edit permission
  d := replace(d, $o$when c in ('pack_item_code','pack_plan',$o$, $n$when c in ('job_type','src_item_code','src_item_name','pack_item_code','pack_plan',$n$);
  -- 4. update: total for repack
  d := replace(d, $o$  if not new.bulk_packing and cardinality(new.jo_pack) > 0 then new.pack_jobs := cardinality(new.jo_pack); end if;$o$, $n$  if not new.bulk_packing and cardinality(new.jo_pack) > 0 then new.pack_jobs := cardinality(new.jo_pack); end if;
  if new.job_type = 'REPACK' then new.total_planned := new.batch_qty; end if;$n$);
  if position('A repack job needs' in d) = 0 or position('''job_type'',''src_item_code''' in d) = 0
     or (length(d) - length(replace(d, 'new.total_planned := new.batch_qty', ''))) / length('new.total_planned := new.batch_qty') <> 2 then
    raise exception 'patch failed';
  end if;
  execute d;
end $$;
