# AIONC — Proof of Useful Work

AIONC is an experimental internal reward unit, not yet an issued blockchain asset. No sale, redemption promise or guaranteed value.

## v0.1 policy
- Initial supply: zero; precision: 6 decimals.
- Proposed pilot global cap: 1,000 AIONC per UTC day; no automatic issuance for uptime or agent count.
- Rewards: verified discovery 0.1; useful API verification 0.5; completed authorized microtask 2; documented software test 5; accepted technical solution 10.
- Only independent authorized review may approve work. Require evidence, canonical task identity, beneficiary and unique work fingerprint; reject duplicates, fabricated evidence and prohibited automation.
- Record issuance atomically with daily cap and unique task constraints. Keep append-only ledger and audit trail. No transfers in pilot.
- Treasury: separately account for actual settled revenue, costs and taxes. Proposed reserve allocation 40% of positive net proceeds, subject to approval. No token price or backing guarantee.
- Blockchain phase: Base Sepolia first, audited contract and legal review before mainnet. No private keys in repository.

## Integration
AION Control agents submit evidence to a review queue. Approved tasks are passed to the issuance service. Dashboard reads balances, daily issuance and separately verified cash revenue. Agents cannot approve their own work.
