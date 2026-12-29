# AION ZeroGPU prototypes — disabled

These prototypes are not production providers. Do not deploy on paid hardware.
Before enabling, verify account eligibility, actual free hardware, model revision and commercial license, runtime compatibility, and authenticated access.

## Shared quota contract
Both engines and existing public ZeroGPU calls must use one account-wide admission controller.
Read the authoritative seconds and runs counters and their separate reset times.
Fail closed if either counter or reset is missing or stale.
Reserve requested GPU seconds (30 image / 90 motion, provisional) and one run atomically before dispatch.
Keep at least ceil(5% of each base quota) unused; include outstanding reservations in admission.
Do not reset reservations at midnight; use the provider's reset windows.
An ambiguous timeout retains its reservation until authoritative reconciliation; do not blindly resubmit.
Never switch to paid hardware, credits, or another account to bypass a quota.
Existing public Spaces and prototypes must share the same controller before activation.

## Acceptance
Test concurrent admissions, exhausted seconds, exhausted runs, independent resets, missing counters, timeout and duplicate job IDs.
Validate real image and MP4 outputs and measured GPU duration on verified free hardware.
Check the platform runtime indicator and model loading strategy before deployment.
No production routing until all acceptance gates pass.
