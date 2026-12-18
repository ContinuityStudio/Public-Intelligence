## Card

Closes #

<!-- Issue number and card ID, for example: Closes #11 (PLT-08). This links the pull request to the card. -->

## What changed

<!-- A short summary of the change. -->

## How to test

```bash
uv run ruff check .
uv run pytest -q
```

<!-- Add any other commands a reviewer should run. -->

## Done when

<!-- Copy the card's "Done when" line and show how this pull request meets it. -->

## Checklist

- [ ] The change stays inside the card's **Touches** list, or I explain why below.
- [ ] New behaviour has tests that use fixtures and make no network calls.
- [ ] Platform code (`pi_platform/`) holds no product knowledge.
- [ ] No credentials, raw personal data or internal documents are included.
- [ ] If I used AI tools, I added the `AI-Assisted Code` label and say which parts below.

## Notes for the reviewer

<!-- Anything outside the card's scope, open questions, or AI-assisted parts. -->
