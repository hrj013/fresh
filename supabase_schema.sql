create table if not exists ventilation_logs (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  log_date date not null,
  minutes int not null check (minutes > 0),
  source text not null default 'timer',   -- 'timer' | 'manual'
  created_at timestamptz default now()
);
create index on ventilation_logs (user_id, log_date);

alter table ventilation_logs enable row level security;
create policy "own rows" on ventilation_logs
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);
