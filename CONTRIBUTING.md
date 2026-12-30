# Contributor Onboarding Guide

Welcome to Public Intelligence. This guide takes you from your first visit to your first merged pull request. Follow it in order. By the end of step 3 you should be able to run the project's tests on your own machine without help.

| Step | What you do | Time |
|---|---|---|
| 1 | [Understand the project](#1-understand-the-project) | 20 min |
| 2 | [Pick a card](#2-pick-a-card) | 10 min |
| 3 | [Set up and run the tests](#3-set-up-and-run-the-tests) | 15 min |
| 4 | [Do the work](#4-do-the-work) | Varies |
| 5 | [Submit your work](#5-submit-your-work) | 15 min |
| 6 | [Hand over for review](#6-hand-over-for-review) | 5 min |

If you get stuck at any step, ask in the team's Discord server (see [Communication](#communication)).

---

## 1. Understand the project

Public Intelligence turns scattered public data into evidence anyone can check. We start in South Africa with the City of Cape Town. Users begin with a question in a search box, and the platform assembles verified evidence for it. The first topic covered in depth is how reliable water is in each ward.

Read these, in this order:

1. [README.md](README.md): what runs today and the folder layout.
2. [pi_platform/BLUEPRINT.md](pi_platform/BLUEPRINT.md): the shared platform and its work packages.
3. [domains/infrastructure/BLUEPRINT.md](domains/infrastructure/BLUEPRINT.md): the first product, Cape Town water.

**The one rule.** The platform owns mechanics, and products own meaning. Code in `pi_platform/` must not know what a "water fault" is. If your change needs product knowledge, it belongs in `domains/` or in that product's dbt models.

**Why care matters here.** Our figures are public and can affect how people see their communities. Every number must trace back to its source. Privacy rules (no individual points, small counts hidden) are not optional.

---

## 2. Pick a card

All work is tracked on the **[GitHub project board](https://github.com/orgs/ContinuityStudio/projects/1)**. Each card is a GitHub issue that matches a work package in a blueprint, for example `PLT-08` in the platform blueprint or `INF-11` in the infrastructure blueprint. The issue title starts with the card ID.

| Column | Meaning |
|---|---|
| **Backlog** | Blocked by another card or a decision, or not open for work yet |
| **Ready** | Unblocked. Pick one of these |
| **In progress** | Assigned and being worked on |
| **Feedback** | Pull request open, waiting for review |
| **Done** | Merged |

**How to choose:**

1. Start with a card in **Ready**. Cards labelled [`good first issue`](https://github.com/ContinuityStudio/Public-Intelligence/labels/good%20first%20issue) are small and well defined.
2. Check the issue's **Blocked by** section and its "Blocked by" relationships. Do not pick a card that is waiting on another one.
3. Read the issue and the blueprint section it links to. Note its **Goal**, **Touches** (files it changes) and **Done when** (how we know it is finished).
4. Check that nobody else is assigned. Assign the issue to yourself and move the card to **In progress**. If you cannot assign yourself, comment "I'd like to take this" and a maintainer will assign you.
5. Post in Discord that you have taken it.

If anything on the card is unclear, ask before you start, not after.

---

## 3. Set up and run the tests

### What you need

| Tool | Why | Install |
|---|---|---|
| Git | Version control | [git-scm.com](https://git-scm.com/downloads) |
| uv | Installs Python 3.12 and all dependencies | [docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/) |
| A GitHub account | Pull requests | [github.com](https://github.com) |

You do **not** need to install Python yourself. `uv` reads `.python-version` and installs Python 3.12 for you. Docker is optional and only needed for local S3 storage work.

The tests use small saved extracts of real data, so they run **without internet access** once dependencies are installed.

### Set up

```bash
git clone <repository-url>
cd public-intelligence
uv sync
```

`uv sync` creates a `.venv` folder with everything installed. Run all commands through `uv run` so they use it.

### Check your setup

```bash
uv run pi doctor
```

It prints one line per check and says how to fix anything that fails.

### Run the checks

Run the same checks that CI runs. All of them must pass before you open a pull request.

```bash
uv run ruff check .                     # 1. Lint
uv run pi registry-check                # 2. Source registry is valid
uv run pi gates-check                   # 3. Gates report (prints status; does not fail)
uv run dagster definitions validate -m pi_platform.orchestration.definitions   # 4. Pipeline loads
uv run pytest -q                        # 5. Tests
```

**What success looks like:**

| Check | Expected output |
|---|---|
| Lint | `All checks passed!` |
| Registry | One `ok` line per source |
| Gates | One line per product, showing each gate's status |
| Dagster | `All code locations passed validation.` |
| Tests | `N passed` with no failures (takes about 20 seconds) |

If every check passes, your setup is complete.

### Common problems

| Problem | Fix |
|---|---|
| `uv: command not found` | Restart your terminal after installing uv, or add it to your `PATH` |
| `pi: command not found` | Run it as `uv run pi`, not `pi` |
| Wrong Python version | Run `uv python install 3.12`, then `uv sync` again |
| Ruff reports errors | Run `uv run ruff check . --fix`, then fix anything left by hand |
| A dbt test fails | Run `cd transform && uv run dbt build --profiles-dir .` to see the full error |

### Optional: run the pipeline for real

These commands fetch live data from the City of Cape Town. You only need them if your card involves fetching or transforming data.

```bash
uv run pi run cct_wards_2026
uv run pi run cct_service_requests --where "CreatedOnDT >= TIMESTAMP '2026-09-01 00:00:00' AND CreatedOnDT < TIMESTAMP '2026-09-02 00:00:00'"
cd transform && uv run dbt build --profiles-dir . && cd ..
uv run dagster dev                      # web UI with the asset graph
```

Keep live fetches bounded (one day, as above). Never commit anything from `data/`.

---

## 4. Do the work

### Create a branch

**Create your branch from the issue**, so the branch, the pull request and the card stay linked.

On GitHub: open the issue, and under **Development** in the sidebar choose **Create a branch**. Keep
`main` as the source and keep the suggested name. It starts with the issue number, for example
`11-plt-08-schema-change-alert-for-arcgis-sources`. Then check it out locally:

```bash
git fetch origin
git checkout 11-plt-08-schema-change-alert-for-arcgis-sources
```

Or do both from the terminal with the GitHub CLI:

```bash
gh issue develop 11 --base main --checkout
```

If you work from a fork (no write access to this repository), create the branch in your fork and
use the same name: issue number, then the card ID and title in lowercase with hyphens.

### Branches we use

| Branch | Purpose |
|---|---|
| `main` | Always stable. Changes arrive only through reviewed pull requests. Every merge deploys to **staging** |
| Issue branches | One per card, created from the issue and based on `main`. Deleted automatically after merge |

### Environments

We host on Railway, with two environments:

| Environment | Updated when | Used for |
|---|---|---|
| **Staging** | Every merge to `main` | Testing merged work together before it goes public |
| **Production** | A maintainer publishes a GitHub release | Public output |

There is no separate QA branch. Staging is where merged work is tested together.

### Write your changes

- Stay inside the card's **Touches** list. If you need to change other files, say why in the pull request.
- Every new feature needs tests. Tests use fixtures in `tests/fixtures/` and must not call the network.
- Keep each commit small and about one thing.
- Run the checks from step 3 before every push.

### Commit messages

Use this format:

```
<type>(<scope>): <short summary>
```

| Type | Use for |
|---|---|
| `feat` | A new feature |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `test` | Adding or fixing tests |
| `refactor` | Code change that neither fixes a bug nor adds a feature |
| `style` | Formatting only |
| `chore` | Build, tooling or dependency changes |

The scope is the area you changed, such as `connectors`, `staging`, `gates`, `transform` or `infrastructure`. Put the card ID at the end of the summary.

```
feat(connectors): add schema-change alert for ArcGIS sources (PLT-08)
fix(staging): keep rows with unknown ward instead of dropping them (INF-03)
docs(infrastructure): add source-bias section to methods page (INF-11)
```

Commit regularly as you make real progress. Push at the end of each session you work, so your work is never only on your machine.

> **Volunteers set their own pace.** Required hours, daily commits and release deadlines apply only to paid team members (fellows, interns and staff). If you are a volunteer, there are no targets or due dates on your cards. See [contributor incentives and terms](docs/tasks/p4-04-contributor-incentives.md).

---

## 5. Submit your work

### Open a pull request

Open every pull request against `main`. The pull request template lists what to include.

Your pull request description must include:

- **Card:** `Closes #<issue number>` with the card ID, for example `Closes #11 (PLT-08)`. This links the pull request to the card and closes the issue on merge.
- **What changed:** a short summary.
- **How to test:** the commands a reviewer should run.
- **Done when:** copy the card's "Done when" line and show how you met it.
- **AI assistance:** if you used AI tools, add the label `AI-Assisted Code` and say which parts (see [Using AI tools](#using-ai-tools)).

### Review rules

- At least **one reviewer** must approve before merge.
- **No self-merges.** Someone else merges your pull request.
- Pull requests are **squash-merged**, so the pull request title becomes the commit message on `main`.
  Write the title in the commit format above.
- Pull requests with failing checks are not merged.
- Reply to every review comment, either with a fix or an explanation.

### Weekly release cycle

| Day | What happens |
|---|---|
| Monday to Thursday | Merge to `main`. Each merge deploys to staging |
| Thursday | Last day to merge for this week's release |
| Friday | A maintainer checks staging and publishes a GitHub release, which deploys to production |

Releases are tagged `vMAJOR.MINOR.PATCH`, for example `v0.2.0`. Publishing a release runs the
release gates in CI: every gate in each product's `question.yaml` must pass and be signed off
(`uv run pi gates-check --require-pass`). If the gates fail, the release does not go to production.

**Hotfixes.** Only critical bugs qualify. All hotfixes must be approved by the project lead. A hotfix
is merged to `main` like any other change, checked on staging, and shipped as a patch release.

---

### Volunteer to review sources

Searches can find sources that nobody has checked yet. To help review them, comment "I'd like to review sources" on a card labelled `data-source`, or ask in Discord. A maintainer adds you. The checklist and target times are in [`03` §7.1](docs/architecture/03-evidence-governance-controls.md#71-review-checklist-and-reviewers-seed-06-decided-30-december-2026). You cannot review a source that you publish.

---

## 6. Hand over for review

When your pull request is open and all checks pass:

1. **Move the card to the Feedback column on the project board.**
2. Check that the pull request appears under **Development** on the issue. If it does not, add `Closes #<issue number>` to the pull request description.
3. Post in Discord that the card is ready for review.

Do not skip step 1. Moving the card to Feedback is what tells the reviewer to review, test and move the task on. **Nothing moves forward until this handover is done.**

---

## Communication

- All project questions, updates and decisions go in the team's **Discord server**. Use the right channel.
- Avoid private messages for project discussion, so that everyone can see decisions.
- Write formally, briefly and respectfully, as if external partners will read it.
- Acknowledge team messages within a reasonable time.
- **Report blockers immediately.** A blocker raised early costs minutes; one raised late costs days.

---

## Using AI tools

AI tools can speed up routine work. You remain responsible for everything you commit.

**Always:**

- Read and understand every line before you commit it. If you do not understand it, do not commit it.
- Check that it follows the project's structure, naming and the one rule (platform owns mechanics, products own meaning).
- Use AI for small, focused pieces. Do not generate whole modules, pipelines or pages in one go.
- Label the pull request `AI-Assisted Code` and say which parts came from AI. Expect a stricter review.
- Fix any bug your AI-assisted code introduces, and add a test for it.

**AI must not write the implementation of:**

- Gates checks and release blocking (`pi_platform/gates/`)
- Privacy rules: small-cell suppression and location coarsening
- Claims store rules, including the rule that explanations are never machine-written
- Licence checks
- Governance records such as `domains/*/question.yaml`
- Security code: authentication, access control, rate limiting and secrets handling

AI can help explain these areas. A person must write and review the code.

**Never paste into an AI tool:**

- Credentials, tokens or `.env` files
- Raw data that contains coordinates or personal details
- Unpublished partner documents or internal plans

**AI does not decide architecture.** It may suggest options. The team decides structure, schemas, naming and API design.

---

## Quick reference

```bash
# Setup
uv sync

# Before every push
uv run ruff check .
uv run pi registry-check
(cd transform && uv run dbt parse --profiles-dir .)
uv run dagster definitions validate -m pi_platform.orchestration.definitions
uv run pytest -q

# Start a card (creates the branch from the issue and checks it out)
gh issue develop <issue-number> --base main --checkout

# Commit
git commit -m "feat(<scope>): <summary> (<CARD-ID>)"
```

**Flow:** pick a **Ready** card on the board → assign yourself → create the branch from the issue → build with tests → open a PR to `main` with `Closes #<issue>` → move the card to **Feedback** → reviewer approves → squash-merged → staging → released to production on Friday.
