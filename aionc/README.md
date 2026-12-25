# AIONC release candidate

> Paused by Mirko on 25 December 2026. To resume: set `AION_AIONC` to `"true"` in `wrangler.jsonc` and remove the `/aionc-*` lines from `public/_redirects`. Search cycles older than two days are not credited afterwards; verified payments are.

A mineable ERC-20. Not audited, not on any real network. No price, redemption, return or liquidity is promised.

There are two contracts in this repository:

- [`contracts/AIONC.sol`](../contracts/AIONC.sol) is the test token published on Base Sepolia at `0x8cfA71d6D36B76e5214b0c1C36f9705aE275109f`. It refuses to start on any other network and its owner can issue without a maximum. Kept as the source of that test.
- [`aionc/contracts/AIONC.sol`](contracts/AIONC.sol) is the mineable candidate described here. A trial copy is on Base Sepolia at `0x85374646Fad7B2F17809D6405269569d28357Cb8` since 24 December 2026.

## Rules in the contract
- 8 decimals. The first units equal the AION Control registry (`aionc_ledger`) at creation, at most 100 AIONC, with a fingerprint of its rows.
- Every other unit is mined: a proof is a nonce with `keccak256(abi.encode(challenge, miner, nonce)) <= target`. It pays only the miner it was made for, whoever sends it.
- Never more than 1,000,000 AIONC issued. The reward starts at 5 and halves every 100,000 solutions.
- The difficulty aims at one solution every 10 minutes. Two solutions are at least one minute apart. After a full day without solutions the target doubles, and again each day, so mining cannot get stuck.
- No owner, manual issue, pause or upgrade. Once published the rules cannot be changed, mistakes included.
- Transfers take no fee. Holders can burn units, for example to use them up for a service; burned units are not issued again.

Mining shows that computing was done. It does not measure what AION Control is worth, and AIONC is not a share in it. After creation the registry and the chain count different things.

`node aionc/settlement.mjs ledger.json` turns a registry export into the two registry arguments of the constructor. It signs nothing.

## Test
Install the dependencies as the CI workflow does, then `forge test`. [The test page](../public/aionc-candidate.html) mines and transfers on that trial copy only; the owner signs each step in MetaMask. The deploy script also accepts a local chain and needs `AIONC_OWNER`, `AIONC_REGISTRY_UNITS` and `AIONC_REGISTRY_HASH`.

Keys stay in the owner's wallet: never in the repository, in Cloudflare or in a chat. A real network needs an independent review and the owner's explicit decision.
