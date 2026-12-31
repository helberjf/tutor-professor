-- Run as database owner after migration 0052. Use a separate database per environment.
-- Enable Cron and pg_net in Supabase. Create these two secrets in Vault first:
-- tutor_jobs_origin = https://your-api.example.com (fixed API origin, no trailing slash)
-- tutor_jobs_secret = the same random JOB_RUNNER_SECRET as the API
do $setup$
begin
  if not exists (select 1 from vault.decrypted_secrets
                 where name = 'tutor_jobs_origin' and decrypted_secret ~ '^https://[a-zA-Z0-9.-]+$')
     or not exists (select 1 from vault.decrypted_secrets
                    where name = 'tutor_jobs_secret' and length(decrypted_secret) >= 32) then
    raise exception 'Configure tutor_jobs_origin and tutor_jobs_secret in Vault';
  end if;
end;
$setup$;

-- No worker HTTP calls when idle. The transactional claim in FastAPI is authoritative.
select cron.schedule('tutor-queue-dispatch', '5 seconds', $dispatch$
  select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name = 'tutor_jobs_origin')
           || '/api/internal/jobs/run',
    headers := jsonb_build_object('Content-Type','application/json','Authorization',
                'Bearer ' || (select decrypted_secret from vault.decrypted_secrets where name = 'tutor_jobs_secret')),
    body := '{}'::jsonb,
    timeout_milliseconds := 310000
  )
  where exists (
    select 1 from public.workitem w
    where w.state in ('pending','running') and w.available_at <= (now() at time zone 'UTC')
      and (select count(*) from public.workitem r
           where r.state = 'running' and r.lane = w.lane
             and r.available_at > (now() at time zone 'UTC')) < case when w.lane = 'ai' then 2 else 1 end
      and (w.lane <> 'ai' or not exists (
          select 1 from public.workitem r where r.lane = 'ai' and r.user_id = w.user_id
            and r.state = 'running' and r.available_at > (now() at time zone 'UTC')))
  );
$dispatch$);

select cron.schedule('tutor-queue-retention', '17 * * * *', $cleanup$
  delete from public.workitem where state in ('cancelled','dead','done')
    and updated_at < (now() at time zone 'UTC') - interval '24 hours';
  delete from cron.job_run_details where jobid in
    (select jobid from cron.job where jobname = 'tutor-queue-dispatch')
    and start_time < now() - interval '24 hours';
$cleanup$);
