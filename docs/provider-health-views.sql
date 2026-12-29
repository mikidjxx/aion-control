CREATE VIEW IF NOT EXISTS aion_provider_health AS
SELECT 'inference' AS category,i.provider AS provider,i.status AS state,NULL AS model,i.enabled,i.zero_cost_verified,i.successful_calls,i.failed_calls,l.daily_limit,l.minute_limit,q.used AS used_today,CASE WHEN l.daily_limit IS NOT NULL THEN MAX(0,l.daily_limit-COALESCE(q.used,0)) END AS internal_remaining,i.last_check_at AS last_check,i.last_error AS error
FROM ai_infrastructure i LEFT JOIN ai_provider_limits l ON l.provider=i.provider LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=date('now')
UNION ALL
SELECT 'media',capability,state,model,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,CASE WHEN updated_at>0 THEN datetime(updated_at/1000,'unixepoch') END,error FROM studio_media_checks;
CREATE VIEW IF NOT EXISTS aion_provider_issues AS
SELECT * FROM aion_provider_health WHERE error IS NOT NULL OR state IS NULL OR state NOT IN ('ready','verified');
