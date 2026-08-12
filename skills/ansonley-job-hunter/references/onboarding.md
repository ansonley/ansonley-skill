# First-run onboarding

## State and progress contract

Persist first-run state in `config.onboarding`. Use these five ordered tasks:

1. `resume_profile`: 读取简历并提取候选人画像
2. `direction_scope`: 确认求职方向与搜索范围
3. `constraints_preferences`: 确认薪资、用工与公司偏好
4. `greeting_reporting`: 配置打招呼、补充消息与结果输出
5. `browser_final_review`: 浏览器准备与最终确认

Each task is `pending`, `in_progress`, `completed`, or `blocked`. Keep at most one task `in_progress`. Update and render the TodoList with:

```bash
python3 <skill-root>/scripts/onboarding_progress.py \
  --config <workspace>/config/config.json \
  --set resume_profile=completed \
  --set direction_scope=in_progress \
  --round 1 \
  --apply
```

Show the returned `markdown` after resume parsing, after every question round, after browser handoff, and before final approval. If the host has a native Todo/plan surface, mirror the same five tasks there; the runtime config remains the resumable source of truth.

Do not show an open-ended time estimate. Show completed tasks and question rounds instead, so the user knows exactly what remains.

## Resume-first interaction

When the user supplies a resume:

1. Read only the supplied file and extract role history, transferable capabilities, industries, seniority, and evidence of impact.
2. Write a draft profile without storing name, contact details, the resume copy, or its absolute source path.
3. Mark `resume_profile=completed`, start `direction_scope`, set `questionRound=1`, and immediately show the TodoList.
4. Ask only decisions that cannot safely be inferred. Put the inferred recommendation in the first option and explain it in one short sentence.

When no resume or structured profile is supplied, run a compact profile interview first. The three-round limit begins after enough profile evidence exists to make concrete recommendations.

## Group questions into no more than three rounds

After resume parsing, do not ask one question per turn. Use at most three rounds, with two or three questions per round. Combine already answered fields and omit irrelevant questions.

### Use native structured questions when available

When the host exposes a structured user-input surface:

- ask two or three short questions in one call;
- give each question two or three mutually exclusive choices;
- put the resume/config-derived recommendation first;
- keep the free-form or `Other` path available for custom cities, salary, roles, message text, links, or exceptions;
- never invent a recommendation for a preference the resume does not support.

The Skill cannot require a Codex-only Plan mode or a specific UI tool. Detect and use the host's available structured question surface. If none exists, use the portable fallback below.

### Portable numbered fallback

Render all questions for the current round in one message:

```text
配置进度 1/5
✓ 读取简历并提取候选人画像
→ 确认求职方向与搜索范围
○ 确认薪资、用工与公司偏好
○ 配置打招呼、补充消息与结果输出
○ 浏览器准备与最终确认

问题进度：第 1/3 轮 · 求职方向

1. 目标岗位
   A. 采用从简历提炼的建议组合
   B. 只保留最核心岗位
   C. 自定义

2. 搜索城市
   A. 采用当前建议城市
   B. 仅远程
   C. 自定义

3. 行业方向
   A. 采用当前高匹配行业
   B. 不设行业偏好
   C. 自定义

请一次回复，例如：1A 2C:厦门、北京 3A。
```

Use actual inferred values in labels or descriptions; the generic wording above is only a layout contract.

### Round 1: direction and scope

Cover up to three decisions:

- target roles plus acceptable adjacent roles;
- search cities, remote scope, and relocation direction;
- preferred and excluded industries.

After the response, update the candidate and search drafts, mark `direction_scope=completed`, start `constraints_preferences`, set `questionRound=2`, and show progress.

### Round 2: constraints and preferences

Cover up to three grouped decisions:

- compensation baseline and location adjustment;
- employment type, outsourcing/dispatch/part-time rules, remote constraints, and relocation;
- company stage/size, seniority, role-content preferences, hard exclusions, and positive exceptions.

Separate hard constraints from soft preferences. Do not turn a vague dislike into a hard exclusion. After the response, draft search keywords, city order, ranking preferences, exclusion rules, exceptions, per-run limit, same-company limit, and required evidence. Mark `constraints_preferences=completed`, start `greeting_reporting`, set `questionRound=3`, and show progress.

### Round 3: greeting and reporting

Explain first: clicking `立即沟通` causes BOSS to send the greeting currently configured in the user's BOSS account.

Cover up to three decisions:

1. Whether the BOSS default greeting is already configured: yes, no, or unsure. Accept a short summary instead of requiring exact text.
2. Supplemental behavior: none, one universal supplemental message, or role-specific supplements. A text/link choice must eventually provide the exact content, but do not expose it in diagnostic logs.
3. Reporting: local records plus chat, an existing Feishu Base, or a newly authorized Feishu Base.

If a selected branch needs an exact message, private link, Base URL, or role mapping that the user did not include, ask once for all missing branch-specific values together. This targeted completion is not a new preference round. Do not restart one-question-per-turn onboarding.

Mark `greeting_reporting=completed` after required values are present. Keep Feishu optional: a missing or failed connection falls back to local records plus chat summary.

## Browser preparation and final review

Browser preparation is an operational task, not a preference questionnaire. It may begin earlier in parallel with profile drafting, but keep `browser_final_review` as the visible final task.

1. Read `browser-backends.md` and run `detect_browser_backends.py`.
2. Select a browser candidate or explicitly select `offline-simulation`.
3. Probe ordinary input and `trustedTextInput` separately on the synthetic fixture.
4. Hand the visible browser to the user for login, SMS, QR, CAPTCHA, or unexpected verification. Pause without consuming another question round.
5. Resume only after explicit confirmation and verify a non-sensitive signed-in marker.
6. Present one consolidated final review: browser status, profile, search strategy, hard constraints, soft preferences, greeting and supplement behavior, reporting destination, limits, and unresolved items.
7. Apply corrections in one combined pass. Mark `browser_final_review=completed` only after the user confirms the complete configuration.

Run final validation:

```bash
python3 <skill-root>/scripts/validate_config.py \
  --config <workspace>/config/config.json \
  --stage onboarding
```

The TodoList becomes `ready` only when all five tasks are complete. Keep the strategy `draft` until reviewed; any later strategy correction still requires the no-contact simulation and explicit user approval before live use.
