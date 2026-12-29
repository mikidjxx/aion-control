# Studio engine utilization (v16)

- A single focused project remains the production authority. Stages retain their validation and checkpoints.
- Agnes is diagnosed independently of the project queue: a four-second original image-to-video job, only the previously verified zero-price model and before the internal price recheck deadline (11 January). A previously completed production clip is sufficient evidence. Only a verified MP4 passes; the diagnostic does not publish or create a project. No ambiguous submission is replayed.
- Agnes and Hugging Face may operate in parallel on distinct scenes of the same episode, with atomic scene claims, separate quota guards and a bounded query budget. An explicit queue rejection can retry; uncertain submissions are not replayed. A rate or quota restriction on one engine does not stop another.
- Protected media checks are available twice per 15-minute window; the remaining radar turn remains available for text checks. Dashboard states distinguish missing configuration, untested, pending, verified and failed.
- Novita and Replicate no-card/no-auto-top-up confirmation recorded in Wrangler configuration. Authentication and balances alone are not authorization for paid inference. No recurring allowance or trial production routing is asserted.
- Existing provider caps, the Cloudflare budget guard, independent review, owner pause and free-price expiry stay authoritative. Not every registered service is safe or eligible for production. Local tests use mocked provider calls, not live API credits.
