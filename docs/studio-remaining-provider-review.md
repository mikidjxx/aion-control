# Remaining Studio providers

## Saturn Cloud
Sources: https://saturncloud.io/blog/150-free-hours/ ; https://saturn-cloud.io/docs/user-guide/getting-started/quickstart/ ; https://saturncloud.io/docs/user-guide/how-to/scale/serverless-gpu-jobs/ ; https://saturn-cloud.io/plans/hosted/ . Historical free allowance 150 hours/month is not evidence of current account GPU entitlement. Jobs and deployments require Hosted Pro or Enterprise according to quickstart. SATURN_TOKEN exists; do not start resources until account-specific zero-cost entitlement is established. Job start POST /api/jobs/{job_id}/start is potentially billable.

## OpenCode
https://opencode.ai/docs/console/api/images explicitly excludes image generation from free tier. OPENCODE_API_KEY exists; do not enable paid image endpoints. Text free model eligibility remains to be verified separately.

## LightCanvas
LIGHTCANVAS_API_KEY exists; authoritative API and free quota remain unverified. No invented endpoint or limit.

Preserve existing D1 routing, AION_DAILY_CALL_LIMIT, AION_MEDIA_PARALLEL, scheduler and zero-spend controls. Documentation only; no live account calls, production activation or deployment verified.
