# BOSS search, greeting, recording, and result scan

## Contents

1. Preconditions
2. Search and detail collection
3. Classification and deduplication
4. Live communication state machine
5. Batch guard and recovery
6. Result scan and reporting

## 1. Preconditions

Validate config for the requested stage. For live work, require `browser.status=ready` and use the selected backend according to `browser-backends.md`. Open BOSS in a dedicated task tab or space and verify the user is logged in; hand off for login or verification when needed. An `offline-simulation` backend cannot enter the live section.

Before a live run, show and confirm:

- active strategy version and approved search scope;
- maximum positions for this run;
- whether a supplemental message will be sent after the automatic BOSS greeting;
- whether role-specific supplemental rules are active;
- local and optional Feishu reporting destinations.

Never infer approval from an old run.

## 2. Search and detail collection

Build current BOSS search URLs from configured keywords and city codes. Observe the live page and extract job-card links without depending on one permanent selector. For each candidate, collect at least:

- stable job URL or current platform identifier;
- title, company, city, salary, experience, education, recruiter name/title when visible;
- company industry, scale, and financing/stage when visible;
- complete JD text from the detail page;
- retrieval time and any missing fields.

Use the detail page as the preferred evidence when list and detail values disagree. Do not invent unknown fields.

## 3. Classification and deduplication

Evaluate title, actual company, company context, and full JD together. Apply rules in this order:

1. hard constraints;
2. hard exclusions with their explicit exceptions;
3. information-required rules;
4. prior communication and local deduplication;
5. same-company run/day limit;
6. soft ranking preferences.

Use precise phrases and scoped semantic rules. Avoid broad single words that can block valid exceptions. If company or industry remains unknown after opening the detail page, route the job to manual review or skip according to config.

Use `(job URL, recruiter)` as the local conversation identity when both are available. A page showing `继续沟通` is authoritative evidence of an existing conversation and must not trigger a new message.

## 4. Live communication state machine

Treat the automatic BOSS greeting and the optional supplemental message as two separate external writes. Never collapse them into one `contacted` flag.

```text
detail_ready
  -> greeting_sent
  -> message_thread_ready
  -> supplement_composed
  -> supplement_sent
  -> supplement_verified
  -> complete
```

When supplemental messaging is disabled, `greeting_sent -> complete`. When BOSS already shows `继续沟通`, record `already_contacted -> skipped` and send nothing. When the default greeting is sent but the supplemental message is not verified, record `partial`, set `needsManualRepair=true`, and preserve the failure reason.

### 4.1 Re-observe the job page

For every approved position:

1. Open its current detail page and re-check all hard constraints.
2. Observe the visible primary action and distinguish `立即沟通`, `继续沟通`, missing, or ambiguous.
3. Treat `继续沟通` as authoritative evidence of an existing conversation. Do not send either the automatic greeting or a supplement.
4. For `立即沟通`, resolve the currently visible control and use a real pointer click. Recalculate its bounds immediately before clicking; do not reuse stored coordinates or assume a DOM `element.click()` produced a user action.

### 4.2 Confirm the automatic greeting

After clicking `立即沟通`, verify visible evidence that BOSS sent the account's configured greeting. On 2026-08-12 the observed page used a greeting-success dialog, with `greet-boss-pop` as one candidate class and text equivalent to “已向 BOSS 发送消息”. This dialog contained no message input. Classes and wording are evidence hints, not a permanent API.

If the dialog is missing, ambiguous, or no longer proves that the greeting was sent, re-observe and retry the pointer action once. If it still cannot be verified, classify the event as `critical_structure` and stop the batch before opening another position. Do not mark the greeting as sent from the click alone.

If supplemental messaging is disabled, this visible greeting evidence completes the position. Record `supplementStatus=not_required`, close the job/dialog as appropriate, and continue through the batch guard. Do not click `继续沟通`, open the message page, or inspect a message input merely to verify a supplement that was not configured.

### 4.3 Enter the newly created message thread

When a supplement is required, use the first genuinely new conversation in the authorized batch as the supplemental-flow canary. Positions already showing `继续沟通` are skipped and do not count as the canary. The canary must complete navigation, conversation identification, send activation, sending, and message readback before the remaining batch is allowed to continue.

For the canary and later supplemental sends, locate the actual clickable control inside the greeting-success dialog whose visible action is `继续沟通`. On the observed page it was a visible `span.btn.btn-sure`; clicking a surrounding text container or invoking `element.click()` did not reliably navigate. Use a real pointer action and verify navigation to the message area.

The preferred path is the successful dialog action because the message page may automatically select the conversation just created. If the message input is not visible:

1. re-observe the current page and refresh the message page once;
2. find the conversation matching the position or recruiter evidence just recorded;
3. use a real pointer action to open that conversation;
4. verify the conversation identity before writing.

Do not blindly send into the first conversation. If the new conversation cannot be identified, if navigation has changed, or if no message input is available after the single fallback, classify the event as `critical_structure`, record the greeting as sent if it was verified, add the position to the manual-repair queue, and stop the batch.

### 4.4 Compose, send, and verify the supplement

On the observed message page, the real input was a contenteditable `div.chat-input`, not a `textarea`, and the send action was a `button.btn-send`. Re-resolve the current controls before every run.

Use this evidence sequence:

1. Select the configured universal or role-specific supplemental content in memory. Do not print a private link or full message into diagnostic logs.
2. Verify the current conversation identity again immediately before focusing the editor.
3. Use a trusted input path that passed `trustedTextInput`: focus the visible editor with a real pointer, clear it through native select-all/delete behavior, and enter the content through native keyboard or an equivalent backend operation that updates controlled application state. For Ego Lite on the currently observed BOSS editor, use macOS Accessibility/native keyboard input scoped to the foreground Ego Lite window.
4. Read the editor back after the page framework processes the input. DOM `textContent`, synthetic `InputEvent`, CDP `Input.insertText`, visible text, or a missing `disabled` attribute cannot independently prove send activation.
5. Use the actual visible send control once with a real pointer action.
6. Require all three postconditions: the target conversation identity still matches, the editor is empty, and the exact new outbound message appears in the current message region. Compare exact ephemeral content in memory or use a non-secret fingerprint; do not write private message content into logs.

If the backend cannot provide trusted input, or any postcondition fails, do not retry with DOM mutation. Re-observe the foreground app, editor, conversation and message region once; retry the trusted path at most once. A click, enabled-looking button, visible draft, or unchanged editor is not success. Record `partial`, add manual repair, and stop the batch on failure. After verification, close the message tab; returning to the job page to check whether the button flipped is unnecessary and must not be used as a substitute for message verification.

### 4.5 Record one explicit outcome

Each processed position needs these independent fields:

| Field | Allowed values | Meaning |
|---|---|---|
| `greetingStatus` | `sent`, `already_contacted`, `failed`, `unknown` | Evidence for the BOSS automatic greeting |
| `supplementStatus` | `verified`, `not_required`, `failed`, `unknown` | Evidence for the configured supplemental message |
| `communicationStatus` | `complete`, `partial`, `failed`, `skipped`, `needs_review` | Overall result, derived from the two fields above |
| `failureClass` | `none`, `recoverable`, `critical_structure`, `platform_risk`, `data_mismatch` | Batch-guard classification |
| `needsManualRepair` | boolean | Whether the supplement still needs manual or authorized automated repair |
| `isSupplementFlowCanary` | boolean | Whether this is the first new conversation used to validate the configured supplemental path |
| `messagePageEntered` | boolean | Whether the runner entered a message thread; this must remain false when no supplement is configured |
| `trustedTextInputUsed` | boolean | Whether the supplement was entered through a capability that passed `trustedTextInput` |
| `conversationIdentityVerified` | boolean | Whether the target conversation still matched immediately before and after sending |
| `editorClearedAfterSend` | boolean | Whether the editor became empty after the send action |
| `outboundMessageVerified` | boolean | Whether the exact new outbound message appeared in the target conversation |

If a supplement is configured, `communicationStatus=complete` is valid only when `greetingStatus=sent`, `supplementStatus=verified`, and all four supplemental evidence booleans are true. A verified greeting plus a failed or unknown supplement is `partial`, not complete. When no supplement is attempted, all four evidence booleans remain false. Preserve a stable local record key, the failure type, timestamp, and exact resume point, but do not persist message secrets in the event log.

## 5. Batch guard and recovery

Evaluate the batch guard after every processed position and before opening the next job:

```bash
python3 <skill-root>/scripts/evaluate_batch_guard.py \
  --input <workspace>/state/current-batch.json \
  --config <workspace>/config/config.json \
  --output <workspace>/state/batch-decision.json
```

Exit code `0` means continue, `2` means stop safely, and `1` means the event or guard contract itself is invalid and therefore also requires a stop.

Stop immediately when any of these occurs:

- a key page assumption fails after one re-observation/retry: greeting confirmation, actionable continue control, message navigation, conversation identity, contenteditable input, send activation, or message readback;
- BOSS asks for login, CAPTCHA, account verification, risk confirmation, or shows a persistent rate/platform block;
- local records disagree with visible page evidence, or an event attempts to report an unverified supplement as complete;
- the configured consecutive same-failure limit is reached, with a safe default of 3;
- at least two anomalies produce a batch anomaly rate at or above 30% after the minimum sample size.

One isolated recoverable network or timing failure can be recorded without stopping. A missing or changed control is not an ordinary per-position miss; it is a structural failure and stops immediately.

When supplements are enabled, the first non-existing-conversation attempt must carry `isSupplementFlowCanary=true`. Any incomplete canary stops immediately, even if the failure might otherwise be classified as an isolated recoverable error. When supplements are disabled, no event may be a supplemental-flow canary and the browser runner must not enter the message page.

On stop, in order:

1. do not open another job;
2. persist every completed, partial, failed, skipped, and review-needed event exactly as observed;
3. write the manual-repair queue for verified greetings whose supplement is missing;
4. report the failure type, affected synthetic/local record keys, processed counts, suspected cause, and precise resume point;
5. wait for explicit user direction; never auto-resume a stopped batch.

After a flow repair, first run one authorized position through the full state machine. Resume the remaining batch only after that single-position result is verified. Do not send recruiter follow-ups beyond the initial automatic greeting and configured supplement.

## 6. Result scan and reporting

After the batch, inspect recent conversations and collect only visible evidence:

- contacted count;
- delivered versus read state when distinguishable;
- meaningful reply, template rejection, resume-request/accepted, and interview/contact-exchange signals;
- unknown or unobservable states.

Keep `delivered`, `read`, `replied`, and `resume_sent/accepted` as distinct stages. Do not upgrade an unknown state.

Write local records first. Report `complete`, `partial`, `failed`, `skipped`, and `needs_review` separately; never hide missing supplements inside the contacted count. Generate a Markdown run report under the runtime workspace and reply with a concise result summary. If Feishu is enabled and ready, synchronize after local persistence. Record sync failures without rolling back the local run.

## Simulation substitution

During online simulation, perform Sections 1-3 with read-only browser actions. In offline simulation, use only complete JDs or exports supplied by the user and report that platform freshness and deduplication were not observed. Replace Sections 4-5 with a local `would_contact` decision event. Do not click either conversation button or write external state. Continue to the report contract in `simulation.md`.
