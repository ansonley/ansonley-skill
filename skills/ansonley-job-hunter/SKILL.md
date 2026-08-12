---
name: ansonley-job-hunter
description: Configure, refine, simulate, and run a privacy-conscious BOSS Zhipin job-search workflow. Use when a user wants guided first-run setup with visible progress and grouped questions, Ego Lite browser preparation, job-search preferences, BOSS greeting-message setup, optional supplemental messages, optional Feishu Base reporting, user-triggered correction of inaccurate matches, a no-contact simulation with complete JDs, or an authorized live search-and-greet run.
---

# Ansonley Job Hunter

Build a user-specific job-search strategy without embedding any candidate defaults in the Skill. Keep installation files separate from runtime data and treat the active workspace configuration as the only source of user preferences.

## Route the request

Choose one route before acting:

| User goal | Required reference |
|---|---|
| First use, missing config, or new machine | Read [onboarding.md](references/onboarding.md), [runtime-layout.md](references/runtime-layout.md), [ego-lite-setup.md](references/ego-lite-setup.md), and [browser-backends.md](references/browser-backends.md) |
| Configure or revise greeting messages | Read [onboarding.md](references/onboarding.md) |
| Search, greet, record, or scan results on BOSS | Read [boss-workflow.md](references/boss-workflow.md), [ego-lite-setup.md](references/ego-lite-setup.md), and [browser-backends.md](references/browser-backends.md) |
| Correct inaccurate matches or exclusions | Read [strategy-feedback.md](references/strategy-feedback.md) |
| Test an optimized strategy without contacting recruiters | Read [simulation.md](references/simulation.md) and [boss-workflow.md](references/boss-workflow.md) |
| Enable a Feishu Base board | Read [lark-optional.md](references/lark-optional.md) |
| Test first-run, prerequisites, or a release from a clean environment | Read [testing.md](references/testing.md) |

Read every reference named for the chosen route before executing it. References are one level deep; do not infer a hidden second workflow.

## Establish the runtime workspace

Resolve runtime output in this order:

1. Use a workspace path explicitly supplied by the user or host agent.
2. Otherwise use `<cwd>/ansonley-job-hunter-workspace`.
3. If the host forbids that location, ask for an allowed path.

When the workspace is absent, run:

```bash
python3 <skill-root>/scripts/init_workspace.py
```

Pass `--root <path>` only when overriding the default. Do not overwrite existing configuration.

After initialization, display and persist first-run progress with:

```bash
python3 <skill-root>/scripts/onboarding_progress.py \
  --config <workspace>/config/config.json
```

Follow [onboarding.md](references/onboarding.md) for task states, grouped question rounds, native structured-question UI, and the portable numbered fallback. Do not return to one-question-per-turn onboarding after a resume has been supplied.

Validate before simulation or live execution:

```bash
python3 <skill-root>/scripts/validate_config.py \
  --config <workspace>/config/config.json \
  --stage <onboarding|simulation|live>
```

## Keep these invariants

- Never copy a candidate name, resume, private URL, Feishu identifier, prior application record, absolute home path, cookie, token, or credential from the Skill or another project.
- Store user-specific values only in the runtime workspace. Keep all bundled templates generic.
- Never collect or save a BOSS password. Hand control to the user for login, SMS, QR code, CAPTCHA, or unexpected account verification; resume only after the user confirms completion.
- Treat BOSS page structure as runtime evidence. Observe the current page before using selectors or coordinates from an earlier run.
- Before a live run, show the intended strategy version, search scope, per-run limit, optional supplemental-message behavior, and reporting destination. Proceed only after the user authorizes that live run.
- Keep the BOSS automatic greeting and optional supplemental message as separate states. When a supplement is required, use the first new conversation as a full-path canary. Treat DOM text assignment, synthetic `InputEvent`, CDP text insertion, or button attributes as insufficient send evidence. Report a position as `complete` only when the intended conversation identity matches, the editor clears after the send action, and the exact new outbound message appears in that conversation. A verified greeting with an unverified supplement is `partial` and enters the manual-repair queue. When no supplement is configured, stop at verified greeting evidence and do not enter the message page.
- Evaluate the batch guard after every position and before opening the next one. A changed key control, missing conversation identity, login/risk challenge, or data mismatch stops immediately; threshold-triggered systemic failures also stop. Persist the exact resume point and never auto-resume.
- Stop after establishing the initial conversation and recording/scanning results. Do not conduct recruiter follow-up, negotiate, or send a resume unless the user separately requests it.
- Keep local records even when the user wants chat-only reporting; deduplication and strategy iteration require durable local state.
- Make Feishu optional. A missing or failed Feishu connection must not block local execution or chat reporting.
- For Feishu, store counts as integers and percentage fields as decimal ratios from 0 to 1. Recompute summaries from detail records and require an exact-key readback after writes; never guess a duplicate match or continue after a unit mismatch.
- In simulation, allow only navigation, reading, scrolling, extraction, and local simulation output. Never click `立即沟通` or `继续沟通`, send text, mutate application records, sync Feishu, or tune strategy from simulated outcomes.

## First-run completion

Complete first-run setup only when:

- the persistent onboarding TodoList is `ready`, all five tasks are complete, and the question round count has not exceeded three;
- the workspace exists and the onboarding validator passes;
- a browser backend is `ready`, or `offline-simulation` is explicitly selected;
- the candidate profile and initial search strategy have been reviewed by the user;
- the user has answered whether the BOSS default greeting has already been edited;
- the user has chosen whether to send a supplemental message after the automatic BOSS greeting;
- optional role-specific messaging is either configured or explicitly skipped;
- Feishu is enabled and verified, or disabled with local-plus-chat fallback recorded.

## Strategy correction and verification

Only change qualitative preferences when the user triggers a correction. Build an impact preview, preserve exceptions, and obtain confirmation before applying a new version. Use:

```bash
python3 <skill-root>/scripts/apply_feedback.py \
  --config <workspace>/config/config.json \
  --feedback <feedback.json> \
  --apply
```

After a confirmed strategy change, run a complete no-contact simulation. Generate the report with:

```bash
python3 <skill-root>/scripts/build_simulation_report.py \
  --config <workspace>/config/config.json \
  --input <simulation-input.json> \
  --output <workspace>/simulations/<run-id>.md
```

Show every `would_contact` position with its complete JD and request a final user rating. If the user identifies inaccurate positions, return to the correction workflow and repeat the simulation.

After the user evaluates every pre-contact position and explicitly approves the result, record the approval:

```bash
python3 <skill-root>/scripts/approve_simulation.py \
  --config <workspace>/config/config.json \
  --simulation <simulation-input.json> \
  --evaluation <evaluation.json> \
  --apply
```

This is the only normal transition from `simulation_pending` to `approved`.

## Host adaptation

Use Ego Lite as the preferred browser path. When it is unavailable, follow [browser-backends.md](references/browser-backends.md): Codex in-app Browser and Chrome Control are supported after a capability probe; Computer Use is a visual last resort; WorkBuddy must use its actual `agent-browser` Skill rather than the preview panel; and `offline-simulation` remains available for user-supplied JDs. Never mark a backend `ready` from installation evidence alone.

## Live-run safety utilities

The browser runner must write one event after every processed position and call:

```bash
python3 <skill-root>/scripts/evaluate_batch_guard.py \
  --input <workspace>/state/current-batch.json \
  --config <workspace>/config/config.json
```

Continue only on exit code `0`. Exit code `2` is a deliberate circuit-breaker stop; exit code `1` means the state contract is invalid and also stops the run. For Feishu summaries, derive and validate fields with `scripts/build_lark_summary.py` according to [lark-optional.md](references/lark-optional.md).

## Validate this Skill

For maintenance or redistribution, read [testing.md](references/testing.md) and run:

```bash
python3 <skill-root>/scripts/self_test.py
python3 <skill-root>/scripts/privacy_scan.py <skill-root>
python3 <skill-root>/scripts/run_isolated_smoke.py
```

The tests use a temporary Skill install, empty HOME and synthetic positions only. They do not access BOSS, Ego Lite, Feishu, or a real resume. Use a clean macOS VM or spare Mac for the actual Ego Lite DMG and GUI-onboarding acceptance; a temporary HOME or new user cannot hide an existing system `/Applications` install.
