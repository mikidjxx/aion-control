# Studio short acceptance — Raptor

Target: autonomous 15–20 second cartoon 2.5D vertical short, new assets, 1080x1920, English voices where appropriate, music and effects. No additional paid services.

## Implementation checks
- Persist requested duration as structured project data; propagate through planning, screenplay, shot allocation, rendering and final validation. Preserve legacy episode defaults.
- Short screenplay must fit duration; avoid fixed 30-line/three-act episode requirements.
- Validate actual duration, dimensions and audio streams using ffprobe, not planned metadata.
- Check character consistency, legible action, motion, parallax, audio clipping and asset rights.
- Require fresh asset IDs for explicit regeneration, without deleting unrelated projects.
- Checkpoint each stage; retry bounded failures without duplicate spending.
- Record provider usage and actual render evidence. Reject paid fallback.

## Regression cases
1. 15–20 s short succeeds with measured 18 s output.
2. 60 s output fails short validation.
3. Legacy 61–120 s episode still validates.
4. Failed render resumes without duplicate assets or publication.
5. Missing free media provider yields explicit blocked state.

Status: acceptance specification only; implementation and live test pending.
