# Optional Feishu Base reporting

Feishu is an output adapter, not a prerequisite for job search, local persistence, feedback, or simulation.

## Choose one path

- `disabled`: keep local records and reply in chat.
- `existing`: resolve a user-provided Base share URL and verify its real structure.
- `create`: create a new Base only after explicit authorization for the external write.

If the host does not have `lark-cli` or the relevant Lark/Feishu skills, keep Feishu disabled and continue locally.

## Authentication and identity

Use the host's current `lark-shared` Skill for configuration, authentication, scope recovery, and user-versus-bot identity. Prefer user identity for the user's own Base. Never store an app secret, access token, verification URL, or device code in the job-hunter workspace.

Use split-flow authorization when user action is required: start authorization, show the unmodified URL and required QR code, end the turn, and finish authorization only after the user confirms.

## Resolve and verify the Base

Use the current `lark-base` Skill and `lark-cli base +...` shortcuts. Resolve a share URL to a real Base token and table IDs. Read the existing tables and fields before writing; do not guess names or IDs.

The minimum logical data model is:

- application records;
- daily/run summaries;
- strategy versions.

An existing Base may use different names. Map by verified fields, not titles alone. For a new Base, present the proposed tables and fields before creation.

## Metric semantics and units

Verify the real field type before mapping. Keep counts and ratios separate:

| Logical field | Meaning | Stored unit |
|---|---|---|
| `contacted` | A BOSS conversation whose automatic greeting was visibly verified; includes `partial` records with a missing supplement | non-negative integer count |
| `read` | Explicitly shown as read; delivered/送达 is not read | non-negative integer count |
| `effectiveReply` | A meaningful recruiter reply or intent signal; a generic delivery state is not a reply | non-negative integer count |
| `resumeRequestedOrAccepted` | The recruiter requested or accepted a resume/intent-screening step; the Skill does not send a resume automatically | non-negative integer count |
| `openRate` | `read / contacted` | decimal ratio from 0 to 1 |
| `replyRate` | `effectiveReply / read` | decimal ratio from 0 to 1 |
| `applicationRate` | `resumeRequestedOrAccepted / contacted` | decimal ratio from 0 to 1 |

Write `0.3158` for 31.58%, never `31.58`. A Feishu percentage field renders the stored decimal as a percentage; writing an already multiplied number can produce 3158%. When the denominator is zero, write `null`, not a guessed zero.

Build the summary fields from verified counts:

```bash
python3 <skill-root>/scripts/build_lark_summary.py \
  --input <workspace>/state/lark-summary-input.json \
  --config <workspace>/config/config.json \
  --output <workspace>/state/lark-summary-payload.json
```

Daily and rolling-seven-day inputs must be recomputed from the application detail records. Do not increment yesterday's summary row or add a prior rolling total.

## Record identity and upsert

Persist locally first and assign each application/conversation a stable local record key. Store the Feishu `record_id` returned by the first successful create in the runtime sync state, then prefer that ID for later updates.

If a legacy record has no saved Feishu `record_id`:

1. query the verified exact business key;
2. if it has one match, update it and save the returned `record_id` mapping;
3. if it has zero matches, create once and save the new `record_id`;
4. if it has multiple matches, stop the sync and report ambiguity.

Do not default to URL-only upsert. The same job URL can have different recruiters/conversations, while recruiter display text can also be enriched later. URL may be used only as a reconciliation fallback when the query returns exactly one unambiguous record; otherwise require user resolution rather than merging records.

Never overwrite previously observed read/reply/resume evidence with an unknown or earlier stage. Synchronize the new `greetingStatus`, `supplementStatus`, `communicationStatus`, and `needsManualRepair` fields when the Base provides mapped columns, so a missing supplement remains visible.

## Write and readback gate

For every create or update:

1. read the current table and field schema;
2. build values using the verified field types and the 0–1 rate contract above;
3. upsert using a stable identity;
4. query the exact business key after the write;
5. require exactly one row;
6. compare all integer counts and decimal ratios with the local payload;
7. when a dashboard or computed block is available, read its computed value and confirm the rendered result is consistent with the stored ratio.

To validate a captured exact-key readback locally, save it as `{"matchCount": 1, "fields": {...}}` and run:

```bash
python3 <skill-root>/scripts/build_lark_summary.py \
  --input <workspace>/state/lark-summary-input.json \
  --config <workspace>/config/config.json \
  --readback <workspace>/state/lark-summary-readback.json
```

A duplicate match, integer/ratio mismatch, value outside 0–1, or dashboard inconsistency is `data_mismatch`: stop the Feishu sync, keep local records authoritative, and warn the user. Do not roll back a successful BOSS communication because reporting failed.

## Sync behavior

Upsert application records with the contract above, update visible result stages without overwriting prior evidence, and compute summaries from records rather than accumulating counters.

Simulation never syncs Feishu. A real-run sync failure produces a local `sync_pending` event and a chat warning; it must not erase or duplicate the local run.
