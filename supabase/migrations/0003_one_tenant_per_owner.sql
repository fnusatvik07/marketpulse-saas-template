-- Dedupe tenants (keep earliest per owner) and enforce one tenant per owner,
-- so concurrent first-login requests can't create duplicates.
delete from public.tenants t
using public.tenants t2
where t.owner_id = t2.owner_id
  and (t.created_at > t2.created_at
       or (t.created_at = t2.created_at and t.id > t2.id));

alter table public.tenants add constraint tenants_owner_unique unique (owner_id);
