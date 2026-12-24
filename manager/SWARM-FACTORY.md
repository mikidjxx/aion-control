# Swarm Factory

> Design note from before the first deployment. For what runs today see [docs/architettura.md](../docs/architettura.md).

100 logical roles across five groups, ten research and ten review per group. Research rounds dispatch at most two sequential advisory tasks via Nexus; review roles are catalogued but not yet dispatched. No live search, account creation, automated submissions or additional scheduled agents. Requires persistent queue, reviewed inputs, source adapters, real provider configuration and integration tests. Dust work is restricted to owner-authorized assets. Survey work must explicitly permit AI participation; never impersonate a respondent. No quota circumvention. Measure accepted work and verified receipts, not agent count.
