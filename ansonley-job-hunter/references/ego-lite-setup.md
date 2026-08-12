# Ego Lite setup and browser capability

Use Ego Lite as the preferred browser for BOSS operations because the workflow needs an authenticated real browser, DOM inspection, real pointer events, dialog recovery, and user handoff. If it is unavailable, route through [browser-backends.md](browser-backends.md).

## First attempt

Attempt the smallest real operation first. If `ego-browser` works, do not run redundant environment probes. If the command is missing or the user asks for installation, follow the installed `ego-browser` Skill's `references/install.md`.

The standard installation flow is:

1. Install the Ego Lite macOS app from `https://lite.ego.app/download` or use the installer shipped with the `ego-browser` Skill after user authorization.
2. Launch Ego Lite and let the user complete its GUI onboarding.
3. Confirm `ego-browser` is on `PATH`; add `~/.local/bin` to the current shell path when necessary.
4. Run a minimal `ego-browser nodejs` command that prints a readiness marker.
5. Open BOSS in a named task space and verify a real viewport.

Do not copy Ego Lite binaries or its bundled Skill into this Skill.

## Required capabilities

Verify these behaviors before a live run:

- reuse or create an isolated task space while retaining the user's login state;
- open and reuse tabs;
- read semantic text and execute page JavaScript;
- perform real coordinate or element-center clicks;
- detect and handle native dialogs through CDP;
- capture the current page state after meaningful actions;
- hand the task space to the user and resume only after explicit confirmation.

If BOSS is logged out, hand control to the user. Never request the password in chat or store it. Treat CAPTCHA, identity checks, and unexpected account prompts the same way.

Do not mark `dialogHandling` as passed only because the API is documented. Trigger one harmless synthetic dialog. If the click times out after opening it, do not repeat the click; recover through the backend's dialog API, Computer Use, or user handoff.

## Browser lifecycle

Reuse the same task space for one job-search goal. Clean up scratch tabs as the run progresses. Close the task space after results are safely recorded, unless the user needs the exact page for manual continuation.

If the user takes control unexpectedly, stop browser actions. Do not seize control back automatically.
