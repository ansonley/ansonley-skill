# First-run onboarding

## State model

Track onboarding as:

```text
not_started -> environment_ready -> strategy_draft -> simulation_pending -> ready
```

Do not ask everything at once. Read a supplied resume or profile first, then ask only for missing decisions.

## 0. Select the browser path

Read `browser-backends.md`, run `detect_browser_backends.py`, and probe the host's available browser tools on the synthetic fixture. Configure one of:

- a browser candidate that will be completed with visible BOSS login and handoff verification; or
- `offline-simulation` when the user has no supported live browser environment.

Do not block profile and strategy drafting while login is pending, but onboarding is not complete until the browser is `ready` or offline simulation is explicitly selected.

## 1. Establish the candidate profile

Accept either:

- a resume or structured profile file the user explicitly provides; or
- a short work-history interview covering recent roles, transferable capabilities, industries, seniority, and evidence of impact.

Collect and confirm:

- target roles and acceptable adjacent roles;
- preferred and excluded industries;
- location, remote/relocation, compensation, seniority, and employment-type constraints;
- company-stage, company-size, recruiter-channel, and role-content preferences;
- known hard exclusions and positive exceptions.

Separate hard constraints from soft preferences. Do not turn a vague dislike into a hard exclusion.

## 2. Draft the search strategy

Generate search keywords, city order, ranking preferences, exclusion rules, exceptions, a per-run limit, a same-company limit, and the information that must be collected before deciding. Explain ambiguous areas and ask the user to approve the draft.

## 3. Configure greeting messages

Explain this platform behavior first: clicking `立即沟通` causes BOSS to send the greeting message currently configured in the user's BOSS account automatically.

Ask in this order:

1. `你是否已经在 BOSS 中编辑好默认打招呼消息？`
2. If yes, ask for the text or a short summary so the workflow can avoid duplicate content. Do not require the user to expose text they prefer not to store.
3. If no or unsure, offer to help draft a concise default greeting and guide the user to set or verify it in BOSS. This assistance is optional; do not block strategy setup.
4. Ask `默认打招呼消息自动发送后，是否还要补发一条消息？` Options are no supplemental message, supplemental plain text, or a supplemental link/message such as a portfolio, project page, or other context.
5. If supplemental messaging is enabled, store the exact content and require send verification in live runs.
6. Ask whether different job types need different messages. Make this optional.

For role-specific messaging, offer two patterns:

- keep one universal BOSS default greeting and send a category-specific supplemental message after it;
- group jobs into separate batches and let the user change the BOSS default greeting between batches.

Do not assume BOSS can select multiple default greetings automatically. Verify the current account UI before promising that behavior.

## 4. Choose reporting destinations

Ask whether the user wants a Feishu Base board.

- No: enable local records and chat summaries.
- Existing Base: collect its share URL only when the user chooses this path, then follow `lark-optional.md`.
- New Base: explain that creating an external resource needs explicit authorization, then follow `lark-optional.md`.

Feishu failure must downgrade to local records plus chat summaries.

## 5. Finish setup

Run onboarding validation. Present the selected browser backend and its status, final profile, strategy, greeting behavior, supplemental-message behavior, reporting destination, and unresolved questions. Mark the strategy `draft` until the user reviews it. After later optimization, use the mandatory simulation workflow before accepting the new version for live use.
