# Repository instructions

This repository contains independently installable, public Agent Skills. Every distributable Skill lives under `skills/<skill-name>/` and must remain self-contained and safe to redistribute.

## Required boundaries

- Never commit real names, resumes, private links, home-directory paths, account identifiers, application records, browser profiles, cookies, tokens, passwords, OTPs, or credentials.
- Use synthetic fixtures and temporary directories for tests. Automated tests must not contact recruiters, log into BOSS, write Feishu data, install GUI software, or mutate an existing browser profile.
- Keep Skill installation files separate from runtime data. Runtime output belongs in the caller's workspace, not inside the installed Skill.
- Treat browser selectors, platform text, external APIs, and third-party installation steps as changeable runtime evidence. Verify before acting.
- Preserve explicit user authorization gates for external writes, software installation, account login, live messaging, repository publication, and paid operations.

## Repository structure

- Put every distributable Skill in `skills/<skill-name>/` so mainstream Skill installers can discover it.
- Every Skill requires `SKILL.md` with only `name` and `description` in YAML frontmatter.
- Put deterministic utilities in `scripts/`, conditional documentation in `references/`, templates in `assets/`, and synthetic browser fixtures in `tests/`.
- Keep installation and contributor documentation at the repository root. Do not add a README or release notes to an installed Skill directory.
- Do not commit generated workspaces, reports containing user data, Python caches, OS metadata, or local Agent settings.

## Validation

Before committing a Skill change, run:

```bash
python3 scripts/test_all.py --isolated
```

If a Skill has its own documented checks, run those too. A successful local synthetic test does not prove that a third-party website or GUI installer is currently compatible; document the remaining live acceptance boundary.
