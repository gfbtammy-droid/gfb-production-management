-- Up to 3 different finished-good (FG) codes per work: one FG code per JOB Packing, aligned with jo_pack
alter table public.job_orders add column if not exists pack_codes text[];

create or replace function public.pack_codes_norm(p_bulk boolean, p_jo_pack text[], p_codes text[], p_main text)
returns text[] language plpgsql immutable set search_path = public as $$
declare r text[]; n int := cardinality(coalesce(p_jo_pack,'{}')); k int := cardinality(coalesce(p_codes,'{}'));
begin
  if p_bulk or n = 0 or k = 0 then return null; end if;
  r := array(select coalesce(nullif(upper(trim(coalesce(p_codes[least(i,k)],''))),''), upper(trim(coalesce(p_main,'')))) from generate_series(1,n) i order by i);
  if exists (select 1 from unnest(r) x where x = '') then
    raise exception 'Setiap JOB Packing perlu kod item FG. / Every JOB Packing needs an FG item code.';
  end if;
  if (select count(distinct x) from unnest(r) x) > 3 then
    raise exception 'Maksimum 3 kod item FG berbeza dalam satu kerja. / A work can have at most 3 different FG item codes.';
  end if;
  if (select count(distinct x) from unnest(r) x) = 1 then return null; end if;  -- one code only: keep using pack_item_code
  return r;
end $$;
revoke all on function public.pack_codes_norm(boolean, text[], text[], text) from public, anon;
grant execute on function public.pack_codes_norm(boolean, text[], text[], text) to authenticated;

do $$
declare d text;
begin
  d := pg_get_functiondef('public.job_guard'::regproc);
  d := replace(d, $o$if new.job_type = 'REPACK' then new.total_planned := new.batch_qty; end if;$o$,
    $n$if new.job_type = 'REPACK' then new.total_planned := new.batch_qty; end if;
    new.pack_codes := public.pack_codes_norm(new.bulk_packing, new.jo_pack, new.pack_codes, new.pack_item_code);
    if new.pack_codes is not null then new.pack_item_code := new.pack_codes[1]; end if;$n$);
  d := replace(d, $o$when c in ('job_type','src_item_code','src_item_name','pack_item_code',$o$, $n$when c in ('job_type','src_item_code','src_item_name','pack_item_code','pack_codes',$n$);
  if (length(d) - length(replace(d, 'public.pack_codes_norm(', ''))) / length('public.pack_codes_norm(') <> 2 or position('''pack_codes''' in d) = 0 then
    raise exception 'patch failed';
  end if;
  execute d;
end $$;
