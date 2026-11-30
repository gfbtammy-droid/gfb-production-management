-- QC photos (bucket qc-photos: private, 10 MB, jpeg/png/webp/heic/pdf) and Item Code Library
alter table public.job_orders add column if not exists qc_photos text[] not null default '{}';
-- job_guard: 'qc_photos' mapped to task job_qc
-- storage policies: app users view, has_perm('job_qc') upload/delete
create table if not exists public.items (code text primary key, kind text not null check (kind in ('WIP','FG')), description text not null,
  barcode text, uom text, pack_size text, customer text, notes text, active boolean not null default true,
  updated_at timestamptz not null default now(), updated_by uuid, updated_name text);
create unique index if not exists items_barcode_uq on public.items (barcode) where barcode is not null;
-- RLS: read = any app user; insert/update = has_perm('item_library'); delete = admin. Trigger items_stamp uppercases code, stamps updater.
-- role_permissions: item_library = planner, operation (admin always)
-- seeded 30/11/2026 with 59 WIP + 25 FG codes taken from existing jobs (description = latest job's product)
