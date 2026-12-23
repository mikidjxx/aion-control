# AIONC — Agent-generated digital asset

Independent from legacy AION. Owners accrue units from independently reviewed authorized agent work. No guaranteed price, redemption, return or liquidity.

## Pilot
Genesis allocation: 50 AIONC to founder. Six decimals. Daily work issuance cap: 1,000 AIONC, separate from genesis. Rewards: discovery 0.1, API verification 0.5, accepted microtask 2, documented test 5, accepted technical solution 10. Standard ERC-20 transfers without token-level fees or locks; network gas applies. Reviewer must verify evidence and canonical unique work identity before crediting; contract prevents repeated work IDs but cannot independently establish evidence validity. Real cash revenue tracked separately.

## Deployment
Base Sepolia only for the supplied script (chain ID 84532). Install pinned dependencies using the CI workflow, then run forge test. Set AIONC_ADMIN, AIONC_REVIEWER (distinct authorized addresses), and AIONC_FOUNDER=0xc4169359b9f61ea8A536D2a917eA3dc73DC15103. Use a funded testnet signer in a local encrypted Foundry keystore, never commit secrets. Simulate first: forge script script/Deploy.s.sol:Deploy --rpc-url https://sepolia.base.org --account aionc-deployer. After reviewing simulation, repeat with --broadcast. Verify receipt, chain, deployed contract address, totalSupply=50000000 and founder balance=50000000 before reporting success. Testnet tokens have no monetary value. Mainnet requires separate review and explicit authorization. Agent integration and independent evidence validation are not yet deployed.
