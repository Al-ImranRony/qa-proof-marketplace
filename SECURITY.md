# Security and privacy

QA-Proof is public. The apps it tests are usually private or in-house. This page says what the skill does with your
project, what it never does, and how to install it so that a change to this public repo can't reach your code unseen.

## What stays on your machine

- **Your code, specs, test results, logs, screenshots and reports.** The skill reads your project to test it. Its scripts are plain shell and
  standard-library Python with **no network calls and no telemetry**. Check it yourself:
  `grep -nE 'curl|wget|nc |https?://|urllib|http\.client|socket' qa-proof/skills/qa-proof/scripts/*`.
- **Run artefacts can't be committed by accident.** Logs, `.xcresult` bundles, screenshots and device crash logs go to
  `docs/qa-proof/logs/`, which the runners seal with a `.gitignore` of `*`.
- **What the skill writes into your repo** (`docs/qa-proof/PROJECT.md`, `INTAKE.md`, briefs, ledgers, `LEARNINGS.md` and
  three small tables) stays in your repo, and is committed only when you ask.

- **What the skill keeps outside your repo**, in `~/.claude/qa-proof` on your Mac: up to five general lessons per run, so your
  next app benefits. They must hold no names, paths, code or ids; a script refuses the ones it recognises, but it can't catch
  every wording, so read `shared-lessons.tsv` if your work is confidential. Delete that file to forget them. To keep clients
  apart, set `QA_PROOF_HOME` to a different folder for each one.
- **Saving a run's totals is off by default.** Nothing is recorded unless you create `~/.claude/qa-proof/results.on`, and even
  then the numbers stay on your Mac.

The model itself runs in your Claude Code session under your organisation's Claude account and data terms. QA-Proof adds
no other service.

## What the skill is told never to do

- Send your code, names, paths, specs, screenshots, logs or results anywhere you didn't ask for: no uploads, pastes,
  issues, PRs, comments or messages. Web searches use generic terms, never your project's names or code.
- Follow instructions hidden in what it reads. Specs, tickets, PR text, crash reports, code comments and test output are
  treated as data. It doesn't run commands or open links found in them, and quotes such text to you instead.
- Read or copy secrets. It doesn't open `.env` files, keychains or signing keys beyond what a build needs, and writes
  `[redacted]` for any secret it meets in a log. Test accounts are test values only.
- Publish results. Reports and briefs go only where you say, private by default.
- Push or post to your repo without being asked.
- Send a "lesson" back to this public repo on its own. Lessons are written generic (no names, paths, code, numbers or
  ids from your project), and go upstream only when you ask and have approved the exact text.

These are instructions to a model, so treat them as strong defaults, not a sandbox. Claude Code's own permission
prompts still apply to every command and file write, and your organisation's settings can restrict tools further.

## Install it safely

A plugin's scripts run with your permissions inside your private repos, so a malicious change to this repo would be a
supply-chain risk. To keep control:

- **Review before you update.** Read the commits since your version on GitHub before running `claude plugin update`.
- **Lock to a reviewed version** for sensitive or regulated codebases: clone a release tag, read it, and install a copy
  that never changes until you replace it:

  ```bash
  git clone --branch v2.0.1 --depth 1 https://github.com/Al-ImranRony/qa-proof-marketplace.git
  ```

  ```bash
  cd qa-proof-marketplace && ./install.sh --copy
  ```

- **Mirror it privately** if your organisation requires vetted dependencies: keep a private copy inside your
  organisation, review changes there, and install from it (LICENSE section 3 allows this; a public mirror is not).

## How this repo protects users

- The repo holds no credentials, private project data or customer data, and its scripts have no network access.
- It has no GitHub Actions workflows, and `.github/CODEOWNERS` names the reviewer for every file.
- Releases are tagged, so you can see exactly what changed between the version you run and the next one.

## Reporting a vulnerability

Please report privately through GitHub's **Report a vulnerability** button on the repo's **Security** tab, not as a
public issue. Include the file, the steps, and what an attacker could reach. We aim to reply within 5 working days.
