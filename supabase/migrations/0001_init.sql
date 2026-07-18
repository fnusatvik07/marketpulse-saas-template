-- MarketPulse multi-tenant SaaS schema (applied to the saas-demo project).
create table public.tenants (
    id          uuid primary key default gen_random_uuid(),
    owner_id    uuid not null references auth.users(id) on delete cascade,
    name        text not null,
    plan        text not null default 'free',
    daily_quota int  not null default 100,
    created_at  timestamptz not null default now()
);
create index tenants_owner_id_idx on public.tenants(owner_id);

create table public.api_keys (
    id           uuid primary key default gen_random_uuid(),
    tenant_id    uuid not null references public.tenants(id) on delete cascade,
    name         text not null,
    key_prefix   text not null,
    key_hash     text not null,
    last_used_at timestamptz,
    revoked      boolean not null default false,
    created_at   timestamptz not null default now()
);
create index api_keys_tenant_id_idx on public.api_keys(tenant_id);
create index api_keys_key_hash_idx  on public.api_keys(key_hash);

create table public.usage_logs (
    id          bigint generated always as identity primary key,
    tenant_id   uuid not null references public.tenants(id) on delete cascade,
    api_key_id  uuid references public.api_keys(id) on delete set null,
    endpoint    text not null,
    status_code int  not null,
    created_at  timestamptz not null default now()
);
create index usage_logs_tenant_created_idx on public.usage_logs(tenant_id, created_at);

alter table public.tenants    enable row level security;
alter table public.api_keys   enable row level security;
alter table public.usage_logs enable row level security;

create policy tenants_select on public.tenants for select to authenticated
    using (owner_id = (select auth.uid()));
create policy tenants_insert on public.tenants for insert to authenticated
    with check (owner_id = (select auth.uid()));
create policy tenants_update on public.tenants for update to authenticated
    using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy tenants_delete on public.tenants for delete to authenticated
    using (owner_id = (select auth.uid()));

create policy api_keys_all on public.api_keys for all to authenticated
    using (exists (select 1 from public.tenants t
                   where t.id = api_keys.tenant_id and t.owner_id = (select auth.uid())))
    with check (exists (select 1 from public.tenants t
                        where t.id = api_keys.tenant_id and t.owner_id = (select auth.uid())));

create policy usage_logs_select on public.usage_logs for select to authenticated
    using (exists (select 1 from public.tenants t
                   where t.id = usage_logs.tenant_id and t.owner_id = (select auth.uid())));

create or replace function public.usage_today(tenant uuid)
returns integer language sql stable security invoker set search_path = ''
as $$
    select count(*)::int from public.usage_logs
    where tenant_id = tenant and created_at >= date_trunc('day', now());
$$;
