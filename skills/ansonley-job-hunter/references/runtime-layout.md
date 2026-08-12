# Runtime workspace

## Default location

Use `<cwd>/ansonley-job-hunter-workspace` unless the user or host agent supplies another writable directory. Resolve every runtime-relative path against this root. Never resolve against the Skill installation directory.

## Layout

```text
ansonley-job-hunter-workspace/
├── .gitignore
├── config/
│   ├── config.json
│   └── strategy-history/
├── data/
│   └── application-records.json
├── feedback/
├── simulations/
├── reports/
├── logs/
└── state/
    ├── manifest.json
    ├── current-batch.json
    ├── batch-decision.json
    └── lark-summary-payload.json
```

`config/config.json` is the single source of active candidate preferences. `data/application-records.json` is the local source for deduplication, the supplemental-message repair queue, Feishu record-ID mappings, and result iteration. Chat and Feishu are presentation/synchronization targets, not replacements for local state.

Files other than `manifest.json` under `state/` are created only when their corresponding batch or Feishu adapter runs. `current-batch.json` must not contain the full supplemental message or a private link; store only job IDs, state evidence, failure types, and the resume point.

## Initialization and recovery

Run `scripts/init_workspace.py`. It creates missing files and directories but never overwrites existing configuration. If the workspace already exists:

1. Validate `config/config.json`.
2. Preserve all existing files.
3. Report missing directories or schema problems.
4. Ask before repairing a conflict that would replace user data.

Store only resource locations and non-secret integration state in config. Keep passwords, cookies, access tokens, app secrets, and temporary authorization codes outside the workspace.

Browser configuration stores only the selected backend, capability booleans, verification scope, time and plain-language notes. Do not store browser profiles, exported auth state, cookie databases, passwords or OTPs in this workspace.

## Upgrade an existing workspace

After upgrading from a version without the guided onboarding TodoList, run `scripts/onboarding_progress.py --config <workspace>/config/config.json --apply`. It adds the generic five-task structure without changing candidate preferences. Review the inferred task statuses before marking any task complete.

The trusted-input repair deliberately invalidates older live-browser readiness: re-run the controlled-contenteditable `trustedTextInput` probe before any live supplement. A `state/current-batch.json` using schema `1.0` cannot be resumed as schema `1.1`; preserve it as historical evidence, close that batch, and create a new batch only after separate live authorization. Never rewrite an active or historical batch to manufacture the new evidence booleans.

## Host-specific output rules

If the agent host requires a project sandbox or artifact directory, use that directory and record it in `state/manifest.json`. If no compliant path can be inferred, ask the user once. Do not fall back to a developer-specific home directory or knowledge vault.
