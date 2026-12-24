# AIONC release candidate

An ERC-20 that mirrors the AION Control registry (`aionc_ledger`). Not audited, not deployed. No price, redemption, return or liquidity is promised.

There are two contracts in this repository:

- [`contracts/AIONC.sol`](../contracts/AIONC.sol) is the test token published on Base Sepolia at `0x8cfA71d6D36B76e5214b0c1C36f9705aE275109f`. It refuses to start on any other network and its owner can issue without a maximum. Kept as the source of that test.
- [`aionc/contracts/AIONC.sol`](contracts/AIONC.sol) is the candidate described here. It replaces an unpublished pilot that used 6 decimals and fixed rewards, which did not match the registry.

## Rules in the contract
- 8 decimals, as in the registry. 50 AIONC at creation, equal to the registry genesis.
- `settle(cumulative, registryHash)` raises the supply to the registry total. The difference goes to the owner. The same or a lower total is refused.
- Never more than 1,000,000 AIONC. At most 1,000 per settlement, one settlement a day.
- Standard transfers: no fee, no block list, no pause.
- Ownership moves only when the new owner accepts. Giving it up ends issue for ever.

The contract does not verify the agents' work. It stores a fingerprint of the registry; the truth of the registry still depends on AION Control.

## Registry and chain
The registry decides how much exists; once settled, units move only on the chain. Do not also apply `migrations/0004_aionc_transfers.sql`: the same unit could then be spent in both places.

`node aionc/settlement.mjs ledger.json` turns a registry export into the two `settle` arguments. It signs nothing.

## Test
[The test page](../public/aionc-candidate.html) publishes this contract on Base Sepolia, settles a registry snapshot and moves one unit; the owner signs each step in MetaMask.

Install the dependencies as the CI workflow does, then `forge test`. The deploy script accepts only Base Sepolia and a local chain, and needs `AIONC_OWNER`. Keys stay in the owner's wallet: never in the repository, in Cloudflare or in a chat. A real network needs an independent review and the owner's explicit decision.
