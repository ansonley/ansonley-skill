# User-triggered strategy correction

Use this workflow only when the user asks to correct inaccurate matches, exclusions, priorities, or search scope.

## 1. Freeze the evidence

Record the run ID, strategy version, job URL, title, actual company, complete JD, prior decision, and the user's correction. Never reconstruct a correction from an aggregate metric alone.

Accept four labels:

- `match`
- `mismatch`
- `borderline`
- `insufficient_information`

Reason codes may include function, industry, seniority, compensation, location, company type/stage, domain-specific experience, duplicate/company frequency, missing evidence, or user-provided free text.

## 2. Propose the smallest rule change

Translate feedback into one or more of:

- hard exclusion;
- soft down-rank;
- positive exception;
- required-information rule;
- search keyword addition/removal;
- company, city, or recruiter-channel weighting change.

Every rule needs an ID, scope, match condition, rationale, source feedback ID, and any exception. Prefer title + company + JD semantics over raw keyword blocking. Preserve valid examples that share a superficial word with the rejected job.

## 3. Preview impact

Before changing config, show:

- which rejected examples become blocked or down-ranked;
- which accepted examples would also change;
- new ambiguous cases;
- exact config additions/removals;
- whether a new search is required to evaluate coverage.

Set `impactPreview.reviewed=true` only after the user reviews this preview. Set `confirmed=true` only after the user approves the proposed changes.

## 4. Apply a new version

Use `scripts/apply_feedback.py`. It rejects stale base versions, unconfirmed feedback, and unreviewed impact previews. Preserve the old strategy snapshot, increment the version, and write a feedback receipt. Never silently edit a qualitative rule from read/reply-rate data.

Quantitative results may suggest limited weighting changes, but they cannot create hard exclusions without user correction and confirmation.

## 5. Regression and forward simulation

Re-evaluate the user's labeled examples:

- every hard mismatch should be excluded or routed exactly as approved;
- previously accepted examples should remain accepted unless the user approved the change;
- exceptions must defeat the corresponding broad exclusion in their declared scope.

Then run a fresh no-contact simulation over current BOSS results. Ask the user to rate every pre-contact position. A new rejection restarts this workflow.
