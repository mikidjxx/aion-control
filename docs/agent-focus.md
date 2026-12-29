# Task chosen in the dashboard

**The free-pool search is off since 25 December 2026, by Master's choice** (`AION_POOL_SEARCH=false` in `wrangler.jsonc`).
No pool round starts, the radar skips faucets and airdrops, and `pools` cannot be chosen. Code and register stay. To start
again, set the value to `true` and publish. Everything below describes how it works when it is on.

The panel "Compito degli agenti" stores one of four choices in D1 (`agent_focus`). Every agent and the
rewards radar read it at the start of each cycle. `POST /api/focus` needs the dashboard token and accepts
only the listed tasks. To go back, pick another task: nothing is deleted.

- `pools`: free crypto that asks only for a public address. Each agent reads its own source, and
  all of them share the page checks in `pool_candidates` (`src/pool-finder.mjs`).
- `paid_work`: published paid tasks only.
- `all` (used until somebody chooses): each agent's own research field, as before, plus the every-minute pool search.
- `paused`: searches, engines and deliveries stop on every clock until another choice. The dashboard and the record of
  proven payments go on, like with the Worker setting `AION_PAUSED=true`.

With `pools` the manager does not plan paid opportunities, so its engine calls are saved for the chosen task.

## Repetition

With `pools` one agent works every minute, in turn, and one more in the main five-minute cycle. Each reads the two sources that
have been waiting longest (`pool_sources`), up to two web searches proposed by an engine (`pool_ideas`), and checks up to three pages. Both searches wait while 15 or more pages are still to check, so writes stay within the free 100,000 rows a day of D1. A source rests between readings:
2 hours for searches, 6 to 12 for lists. A rate limit stops that whole site until it expires. Pages that passed are
read again every 2 hours, those for a person every 12, rejected ones every 7 days.

## Pool rules

- The search only reads pages: it sends no address and claims nothing. CAPTCHAs and refusals are never worked around.
- Rejected: test tokens, wallet connection or signature, deposit or purchase, gambling, mining hardware,
  gas-only faucets, account required, closed. A human check or social task is left to a person.
- Engines read up to two new pages per cycle: those that passed the rules, or a readable one that never mentions an
  address. It must quote the page. It can lower a verdict or ask a person to look, never promote to candidate.
  A page is judged again only when its words change.
- A page that passes is a declaration by that site, not an income. Only the claim step (`src/address-claim.mjs`) sends an address.
- Master uses MetaMask, and has a Dogecoin wallet, so Ethereum-compatible networks, Solana and Dogecoin are searched and checked first. Each row says whether
  Master can receive that coin; the others use no engine tokens.
- An amount is shown only when the page presents it as a payout, otherwise it is "not stated".
- Master can mark a pool as done or discarded (`POST /api/pools`): it leaves the list, is never checked or added again,
  and can be put back. Done means Master made the request, not that a payment arrived.
- Coins that Master cannot receive are rejected, so they never ask for an action.

## Value

On 2026-12-25 Master asked agents to do the small pools alone and to show only the big ones. `src/coin-value.mjs` turns the
stated amount into euro with public Coinbase rates (one read every six hours). The minimum (5 euro unless Master chooses
another in the dashboard, `readMinimum(db,"pools")`) then decides who takes a pool, not whether it counts:

- A page that asks only for the address stays a candidate at any value, known or not. Agents try the small ones, the
  dashboard lists those at or above the minimum. `low_value` and `value_unknown` are notes on such a row.
- A page that needs a person is rejected with the same reasons when it is small: nobody would do it.
- `implausible_value`, more than 2,000 euro for an address alone, is always rejected: a misread figure or a trap.

When the minimum moves, the pages for a person on the other side of it are read again.
This happens before any engine reads the page. Articles, social posts, lists and "about" pages are `not_a_pool`.
`value_eur` keeps the value, and `claim` the one request the page describes on its own site when the public address is the
only thing to fill in. Sending it is the job of the separate claim step, never of the search.

## Automated claims

Master asked on 2026-12-24 for rewards that a program could claim. Agents search for services with a claim API or that
welcome bots, and one of every three searches proposed by an engine is about them. Each checked page records what it
says in its own words: `allowed`, `api` (an API exists, its terms still have to be read), `forbidden`, or nothing.
A ban wins over any permission. On 2026-12-25 Master asked agents to paste the public address
themselves: `src/address-claim.mjs` does it under its own, stricter checks.

## Where agents look

Web searches in ten languages, Hacker News, GitHub, public Mastodon posts, prize registers and lists of pools. A page
that turns out to be a list is no pool, but its links join the queue while fewer than 60 pages wait. Redirects are
followed up to four times. When a page cannot be read, `failure` keeps the HTTP status or the error.

A "Login" entry in a menu does not count as a required account when the page has a form with the address as its only
field, that form does not start a login, and the page does not mention a payout service such as FaucetPay.

## Learning from Master

`src/pool-lessons.mjs` turns Master's choices into rules that every cycle follows and the dashboard shows:

- A site discarded because it pays too little, is not trusted or is broken brings no more pages. So does a site
  discarded twice without such a reason. A site with a pool marked as done is never excluded.
- "No wallet" excludes that coin's network, unless a pool on it was marked as done.
- Engines receive done and discarded pools as examples when they propose new searches.

Putting a pool back removes its lesson.

## Learning from results

`src/pool-outcomes.mjs` counts the finished checks every 15 minutes and keeps the result in `pool_learning`:

- A site with three or more judged pages and no usable one brings no more pages. Shared hosts such as GitHub are exempt.
- A list with eight or more judged pages and no usable one is read four times less often.
- Each page keeps the search or list it came from (`origin`). Engines see, for their earlier searches, how many pages
  were usable and what stopped the others, together with the most frequent obstacles.

Pages that could not be read do not count. Rejected pages leave the register after three days, so sites and lists that
were put aside are tried again.

