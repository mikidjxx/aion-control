# Manager integration

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

Cloudflare Pages: bind a D1 database as AION_DB and set MANAGER_TOKEN as a secret. Do not commit the token. The authenticated /api/manager endpoint accepts POST {event:{id,agent,jobId,source,status}} or POST {jobs:[...]}. GET returns recent shared history and the current logical agent slot. Agents must explicitly call this endpoint; it does not execute them. Payment verification is not connected; paid events are deliberately rejected until a trusted receipt verifier exists. Run node --test manager/core.test.mjs before merging. Five-minute slots are logical, not a scheduler. Configure an external authorized scheduler and agent adapters separately.
