-- Machine / line list: add "REPACK / REWORK" for repack jobs (other lines unchanged)
insert into public.machines(name, active, sort_order)
  select 'REPACK / REWORK', true, coalesce(max(sort_order),0)+1 from public.machines
  on conflict (name) do nothing;
