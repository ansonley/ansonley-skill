# No-contact simulation

Run this after an optimized strategy needs verification or whenever the user asks to preview what the Skill would contact.

## Read-only action contract

Allow only:

- open, switch, and close tabs;
- navigate, search, scroll, and wait;
- read semantic text, inspect DOM state, and extract page data;
- capture screenshots for verification;
- write local files under the runtime workspace.

Forbid:

- clicking `立即沟通` or `继续沟通`;
- typing or sending any message;
- changing BOSS settings or profile data;
- writing live application records or reporting a position as contacted;
- syncing Feishu;
- using simulated results as response-rate evidence for automatic tuning.

If an action is ambiguous, stop before the click and inspect again.

## Execute the full selection pipeline

Use the same search queries, detail extraction, hard constraints, exclusion rules, exceptions, deduplication, same-company limits, ranking, and per-run limit as a live run. For each final candidate, create a local `would_contact` decision instead of a conversation action.

Open every `would_contact` detail page and collect the complete JD. A preview without the complete JD is incomplete and must not be presented for final evaluation.

## Simulation input contract

The report builder expects:

- `mode` equal to `simulation`;
- empty `communicationActions` and `externalWrites` arrays;
- a run ID, strategy version, scope summary, and candidate list;
- each candidate labeled `would_contact`, `skip`, or `needs_review`;
- every `would_contact` candidate to include title, company, URL, retrieval time, complete JD text, match reasons, and uncertainties.

## Report and user evaluation

Save `simulations/<run-id>.md` with:

1. strategy version and search scope;
2. total candidates, skipped, manual-review, and pre-contact counts;
3. every pre-contact position with metadata, full JD, match reasons, applicable exceptions, and uncertainty;
4. a concise skipped/manual-review summary with rule IDs;
5. an evaluation table where the user can mark `accept`, `reject`, or `borderline` and add a reason.

Do not mark the strategy ready based on an agent self-review. Ask the user for the final evaluation. If the user rejects a position, route it to `strategy-feedback.md`, apply an approved new version, and repeat the simulation.

When every pre-contact job has a user rating and the user explicitly chooses `approve`, write an evaluation JSON from `assets/simulation-evaluation.template.json` and run `scripts/approve_simulation.py --apply`. The script refuses missing ratings, stale versions, rejected jobs, mismatched run IDs, or simulations containing communication/external actions.
