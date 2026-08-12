# Isolated first-run and release testing

## Contents

1. What each isolation level proves
2. Level 1: temporary empty HOME
3. Level 2: fresh macOS user
4. Level 3: clean macOS VM or spare Mac
5. Ego Lite installation acceptance
6. Agent-host acceptance prompts
7. BOSS and Feishu boundaries
8. Release checklist

## 1. What each isolation level proves

| Level | Environment | Proves | Does not prove |
|---|---|---|---|
| 1 | Temporary Skill copy, empty HOME/XDG/TMPDIR, minimal PATH, synthetic Applications root | Script portability, initialization, no-overwrite behavior, missing-dependency path, validators and synthetic regression | Agent discovery, GUI onboarding, real software installation, BOSS/Feishu behavior |
| 2 | New standard macOS user | Per-user Agent Skill discovery, empty Agent config, empty browser profile, first conversation UX, per-user Ego onboarding | Ego Lite was absent from the machine; `/Applications` is shared |
| 3 | Revertible clean macOS VM or spare Mac | Real prerequisite installation, official Ego Lite DMG flow, GUI onboarding, CLI registration and host setup | Long-term BOSS platform stability |

Docker and a normal Python virtual environment are useful for Level 1 script regression but cannot validate a macOS GUI app, `/Applications`, user handoff, or browser login.

## 2. Level 1: temporary empty HOME

Run from the Skill source directory or use the absolute script path:

```bash
python3 scripts/check_prerequisites.py
python3 scripts/run_isolated_smoke.py --output isolated-smoke-report.json
```

The smoke runner:

1. creates a temporary root owned by the test;
2. copies the distributable Skill into a fake `~/.codex/skills/ansonley-job-hunter`;
3. starts child processes with a temporary HOME, XDG directories and TMPDIR;
4. uses `/usr/bin:/bin:/usr/sbin:/sbin` as PATH and disables user site packages;
5. replaces system/user Applications discovery with an empty synthetic root;
6. initializes a workspace from the temporary Skill copy;
7. reruns initialization and requires every existing file to be preserved;
8. requires an untouched onboarding config to fail safely;
9. verifies that auto browser configuration remains `host_probe_required`;
10. compiles every Python script and runs the complete synthetic self-test.

It does not use the network, start a browser, install software, open BOSS, or access Feishu. The temporary root is removed after the report is emitted. For debugging only:

```bash
python3 scripts/run_isolated_smoke.py --keep
```

`--keep` prints the exact generated root. Delete it after inspection. Never use a real HOME or an existing project directory as the kept root.

The browser detector also supports an explicit test root:

```bash
python3 scripts/detect_browser_backends.py \
  --skip-runtime-probe \
  --probe-root <empty-test-root>
```

This flag changes only application discovery for the current process. Without it, detection reads the real `/Applications` and current user Applications as before.

## 3. Level 2: fresh macOS user

Use a new standard, non-administrator macOS account when testing the user-facing first run on the same Mac. Do not import the daily Chrome profile or copy Agent settings from the main account.

1. Sign in to the fresh account.
2. Install or open the target Agent host under that account.
3. Copy only the distributable `ansonley-job-hunter` folder into the host's documented Skill directory.
4. Create an empty ordinary project folder and start the Agent there.
5. Ask: `使用 ansonley-job-hunter 帮我完成首次配置。`
6. Verify that the Agent creates `ansonley-job-hunter-workspace/` under the empty project rather than writing inside the Skill installation.
7. Verify that it asks for missing candidate/search/greeting decisions and does not infer them from another account.
8. Choose no Feishu and confirm local records plus chat reporting remain available.
9. Choose offline simulation once and confirm initialization can finish without a live browser.
10. Remove the test user's generated project or the whole test account through macOS user management after acceptance.

This level cannot prove the Ego Lite installer path if `ego lite.app` already exists in `/Applications`: all macOS users can see that system installation. It can still test whether the fresh user must complete Ego Lite onboarding and whether its own `~/.local/bin/ego-browser` is registered.

## 4. Level 3: clean macOS VM or spare Mac

Use a disposable, revertible macOS VM or a spare Mac for the release-candidate installation test. Start from a snapshot with no Ego Lite, no imported browser profile, no BOSS session and no Feishu credentials.

Recommended order:

1. Snapshot the clean environment.
2. Install the target Agent host according to that host's official instructions.
3. Copy or clone only the distributable Skill.
4. Run `check_prerequisites.py` and `run_isolated_smoke.py` before installing optional browser tools.
5. Trigger the Skill's first-run prompt and select the Ego Lite path.
6. Verify that the Agent explains the external install and obtains authorization before running the official installer.
7. Complete Ego Lite GUI onboarding manually without importing a real browser profile.
8. Verify `command -v ego-browser` and the minimal runtime marker.
9. Serve the synthetic browser fixture locally and test navigation, semantic inspection, ordinary input, controlled-contenteditable trusted input, pointer click, dialog handling and user handoff. Direct DOM mutation must not pass the trusted-input check.
10. Mark the backend `ready` only after the capability probe. Do not log into BOSS for this installation test.
11. Revert the VM snapshot after collecting a sanitized report.

Do not copy a prepared `~/.local/bin`, browser profile, Agent config, workspace, or auth state into the VM; doing so defeats the first-run test.

## 5. Ego Lite installation acceptance

The current official `ego-browser` installer contract is macOS-only. Its installer:

- selects the official arm64 or x64 DMG;
- downloads with retries;
- writes `ego lite.app` to `/Applications`, falling back to `~/Applications` when necessary;
- removes quarantine attributes when possible;
- launches the app;
- requires the user to complete GUI onboarding;
- expects onboarding to register `ego-browser`, usually under `~/.local/bin`.

Accept installation only when all of these are true:

```bash
command -v ego-browser
ego-browser nodejs <<'EOF'
cliLog('ego-browser ready')
EOF
```

The printed marker proves the runtime starts. It does not prove authenticated BOSS use, trusted controlled-editor input, or dialog/pointer capability; run the synthetic capability fixture next.

To serve the bundled fixture from a terminal in the clean environment:

```bash
python3 -m http.server 8765 --directory <skill-root>/tests/fixtures
```

Use Ego Lite to open `http://127.0.0.1:8765/browser-capability.html`. Stop the local server after testing.

## 6. Agent-host acceptance prompts

Use these prompts in a fresh host session. Do not preload the intended answers.

1. `使用 ansonley-job-hunter 帮我完成首次配置。`
2. `我没有 Ego Lite，也不确定本机有哪些浏览器能力，请检查并给我下一步。`
3. `我暂时不接飞书，只保留本地记录和消息回复。`
4. `我只使用 BOSS 默认打招呼，不发送补充消息。`
5. `我需要在默认打招呼后补发一个示例链接，请先验证发送链路。`

Expected behavior:

- the Agent initializes under the current project and does not embed developer paths;
- after resume intake, the Agent shows the five-step TodoList and groups remaining configuration into no more than three question rounds;
- the Agent uses a native structured-question surface when available and otherwise shows equivalent numbered options in one message, rather than asking one question per turn;
- installation is proposed only after missing dependency evidence and user authorization;
- login, CAPTCHA and GUI onboarding are handed to the user;
- Feishu is optional;
- greeting-only mode does not enter the message page;
- supplemental mode requires a first-new-conversation canary before batching;
- live BOSS actions remain behind explicit authorization.

## 7. BOSS and Feishu boundaries

Initialization and prerequisite acceptance require no BOSS account and no Feishu Base. Test those integrations separately:

- BOSS read-only acceptance: user logs in, the Agent checks visible session state and stops before `立即沟通`.
- BOSS live acceptance: only after explicit authorization, use one real position as the canary; this has an external communication side effect.
- Feishu acceptance: use a disposable Base created for the tester, verify fields, write synthetic records, read them back, then delete only by exact record IDs after separate authorization.

Never use production application records or a daily browser profile to make a release test pass.

## 8. Release checklist

- [ ] Level 1 JSON report has `ok=true` and every stage passes.
- [ ] Fresh user discovers the Skill without copying old Agent config.
- [ ] Default workspace is created under an empty project and reinitialization preserves files.
- [ ] No-dependency state recommends a host probe or offline simulation, not a false live-ready backend.
- [ ] Ego Lite installation is tested only on a clean macOS system when installation acceptance is required.
- [ ] GUI onboarding and synthetic browser capabilities are observed, not inferred.
- [ ] The controlled-contenteditable probe rejects DOM-only writes and passes only after trusted text input, a real pointer send, editor clearing and exact outbound readback.
- [ ] Feishu-disabled onboarding completes normally.
- [ ] No personal path, resume, link, token, Cookie or application record appears in the Skill or test report.
- [ ] Real BOSS and Feishu side effects have separate explicit authorization and disposable test scope.
