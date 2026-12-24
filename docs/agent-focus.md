# Task chosen in the dashboard

The panel "Compito degli agenti" stores one of three tasks in D1 (`agent_focus`). Every agent and the
rewards radar read it at the start of each cycle. `POST /api/focus` needs the dashboard token and accepts
only the listed tasks. To go back, pick another task: nothing is deleted.

- `pools`: free crypto that asks only for a public address. Each agent reads its own source, and
  all of them share the page checks in `pool_candidates` (`src/pool-finder.mjs`).
- `paid_work`: published paid tasks only.
- `all` (used until somebody chooses): each agent's own research field, as before.

With `pools` the manager does not plan paid opportunities, so its engine calls are saved for the chosen task.

## Pool rules

- Pages are only read. No address is sent, nothing is claimed, CAPTCHAs and refusals are never worked around.
- Rejected: test tokens, wallet connection or signature, deposit or purchase, gambling, mining hardware,
  gas-only faucets, account required, closed. A human check or social task is left to a person.
- An engine is called only for a page that passed the rules, once. It must quote the page and can only
  lower the verdict.
- A page that passes is a declaration by that site, not an income. Sending an address needs Mirko's yes.
