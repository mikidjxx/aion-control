-- Read-only live audit. Run after the existing registry and quota observer have initialized.
SELECT i.provider,i.infrastructure_type,i.enabled,i.status,i.zero_cost_verified,
 l.reviewed,l.daily_limit,l.minute_limit,l.evidence_ref,l.reviewed_at,
 COALESCE(q.used,0) AS local_attempts_today,
 CASE WHEN q.minute=CAST(strftime('%s','now') AS INTEGER)/60 THEN q.minute_used ELSE 0 END AS local_attempts_this_minute,
 CASE WHEN l.daily_limit IS NOT NULL THEN MAX(0,l.daily_limit-COALESCE(q.used,0)) END AS local_remaining,
 o.status AS observation_status,o.checked_at AS observation_at,o.used AS observed_used,
 o.daily_limit AS observed_limit,o.remaining AS observed_remaining,
 i.successful_calls,i.failed_calls,i.last_check_at,i.last_error,
 CASE WHEN i.zero_cost_verified<>1 OR i.zero_cost_verified IS NULL THEN 'zero_spend_unverified'
 WHEN l.reviewed<>1 OR l.reviewed IS NULL THEN 'limits_unreviewed'
 WHEN i.enabled<>1 OR i.enabled IS NULL THEN 'disabled'
 WHEN q.used>=l.daily_limit THEN 'local_daily_exhausted'
 WHEN o.remaining=0 THEN 'observed_exhausted'
 WHEN i.status<>'ready' THEN 'not_ready'
 ELSE 'review_live_diagnostic' END AS audit_flag
FROM ai_infrastructure i
LEFT JOIN ai_provider_limits l ON l.provider=i.provider
LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=date('now')
LEFT JOIN ai_quota_observations o ON o.provider=i.provider
ORDER BY i.provider;
-- Separate media capability records: no inference quota or account credit inferred.
SELECT capability,model,state,error,polls,CASE WHEN updated_at>0 THEN datetime(updated_at/1000,'unixepoch') END AS last_check_utc
FROM studio_media_checks ORDER BY capability;
