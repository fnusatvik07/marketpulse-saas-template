-- Small free tier so the daily rate limit is easy to demo in class.
alter table public.tenants alter column daily_quota set default 5;
update public.tenants set daily_quota = 5 where plan = 'free';
