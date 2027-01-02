insert into public.app_settings(key, value, label) values ('last_backup', '', 'Date of the last full backup download (set by the app)') on conflict (key) do nothing;
