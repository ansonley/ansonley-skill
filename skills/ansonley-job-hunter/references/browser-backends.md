# Browser backend selection

Select a browser backend by verified capability, not by brand name or application presence. A live run requires current evidence for every required check.

## Selection order

1. Prefer Ego Lite when its runtime works and the authenticated BOSS session can be demonstrated.
2. In Codex, use the in-app browser when a separate login is acceptable; use Chrome Control when the user's existing Chrome session is required.
3. In WorkBuddy, use its `agent-browser` Skill, not the preview panel. Run it headed for manual authentication.
4. Use Computer Use only when a more structured browser surface is unavailable or needs visual recovery.
5. If no live backend passes, select `offline-simulation` and operate only on user-supplied JDs or exports.

Run local discovery first:

```bash
python3 <skill-root>/scripts/detect_browser_backends.py
```

Local discovery cannot enumerate host tool permissions. Probe any Codex or WorkBuddy browser capability through the host itself, then persist the result with `configure_browser_backend.py`.

## Required live checks

All checks must pass in the selected backend before setting `browser.status=ready`:

- `navigation`: open and reuse a dedicated test tab.
- `semanticInspection`: read the current page through DOM, accessibility, or another reliable structured surface.
- `input`: enter synthetic text and read it back.
- `trustedTextInput`: focus a controlled `contenteditable`, enter text through a trusted/native input path, activate its send state, use a real pointer action, and verify both editor clearing and exact outbound readback. DOM assignment, synthetic events, or visible text alone fail this check.
- `pointerInput`: dispatch a real click, not only call page JavaScript.
- `dialogHandling`: detect and resolve a browser-native dialog, or prove a deterministic user-handoff recovery.
- `userHandoff`: give the visible browser to the user for login, verification, CAPTCHA, or interruption, and resume only after explicit confirmation.
- `authenticatedSession`: after user login, read a non-sensitive signed-in marker on BOSS without inspecting cookies or storage.

The synthetic page at `tests/fixtures/browser-capability.html` covers navigation, inspection, ordinary input, controlled-contenteditable trusted input, pointer actions, and dialogs without accessing BOSS. Authentication and handoff require a visible user-controlled run.

## Backend rules

### Ego Lite

- Use one named task space for one job-search goal.
- Reuse its tabs and inherit login state only through Ego Lite's supported browser model.
- Hand the task space to the user for login and verification. Never auto-take control back.
- For the current BOSS supplemental-message editor, use Ego Lite for navigation and semantic verification, then focus the visible editor and type through macOS Accessibility/native keyboard control scoped to the foreground Ego Lite window. Do not use DOM `textContent`, synthetic `InputEvent`, or CDP insertion as the send path unless a later controlled-contenteditable probe proves that path updates application state.
- If a native dialog causes an input timeout, do not repeat the click. Attempt the documented dialog recovery once; otherwise hand off or use Computer Use.

### Codex in-app browser

- Use a new controlled tab and its separate browser state.
- If logged out, make the browser visible and ask the user to sign in there.
- Keep a login tab as a handoff only while user action is pending; clean up scratch tabs afterwards.
- Do not claim that it reuses Chrome cookies or profiles.

### Codex Chrome Control

- Use a newly created, task-named tab group. Do not inspect or claim unrelated user tabs.
- It can use the user's signed-in Chrome session; verify the active BOSS account visually without reading cookies, storage, history, or passwords.
- If extension control is interrupted, stop. Resume only after the user returns control.
- Use Computer Use only for visual recovery that the extension cannot complete, then re-observe page state before continuing.

### Computer Use

- It can observe the active window, tab titles and visible page. Ask the user to prepare a clean dedicated Chrome profile or window before the first state capture.
- Prefer accessibility element indices from the latest app state; refresh state after every meaningful action.
- Use accessibility/native keyboard input for a controlled contenteditable only after verifying the intended foreground app and conversation; do not expose unrelated windows or reuse a stale element index.
- Fall back to screenshots and coordinates only when the accessibility tree is incomplete.
- Use a dedicated Chrome tab or window and a smaller per-run limit.
- It has no stable DOM/CDP contract. Re-check the visible page after each click and do not batch irreversible actions.

### WorkBuddy agent-browser

- Load WorkBuddy's `agent-browser` Skill and let its supported setup flow install the CLI and Chromium when authorized.
- Use headed mode for first login. Do not type credentials supplied in chat.
- Prefer a dedicated persistent profile outside the Skill installation directory. Do not place auth state in the repository or a synced report folder.
- A preview webview is not sufficient; require snapshot, input, click, dialog, session and cleanup probes from the actual automation CLI.

### Offline simulation

- Accept complete JDs or a user-supplied export as input.
- Do not claim live BOSS coverage, current availability, successful greeting, or deduplication against unseen platform records.
- Keep the normal strategy correction, full-JD report and user evaluation gates.

## Login and interruption

Never ask the user to paste credentials into chat. Open the chosen visible browser and ask the user to complete login, QR, SMS, CAPTCHA or unexpected account verification there. Stop all browser actions while the user has control. Resume only after an explicit confirmation and first re-read the current page.

## Persisting evidence

Use:

```bash
python3 <skill-root>/scripts/configure_browser_backend.py \
  --config <workspace>/config/config.json \
  --backend <backend> \
  --verification-scope <installed|synthetic|authenticated> \
  --pass <check-or-all> \
  --apply
```

Do not mark `authenticated` or pass `authenticatedSession` from documentation alone. A `ready` status is derived only when every required check is true in an authenticated run.
