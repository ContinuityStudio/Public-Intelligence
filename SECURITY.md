# Security policy

## Reporting a problem

Please report security vulnerabilities and privacy problems **privately**. Do not open a public
issue, pull request or Discord message about them.

Use GitHub's private reporting:
[Report a vulnerability](https://github.com/ContinuityStudio/Public-Intelligence/security/advisories/new).
Only the maintainers can see the report.

Include:

- what the problem is and where it is (file, endpoint, dataset or published figure);
- how to reproduce it;
- what an attacker, or anyone reading the output, could do with it.

## What counts

Report it privately if it involves any of these:

- **Code:** a vulnerability in the pipeline, CI workflows or dependencies, or exposed credentials.
- **Privacy:** published output that could identify a person or a household, for example individual
  locations, small counts that were not suppressed, or personal details in raw or staged data.
- **Integrity:** a way to change published figures, provenance records or gate sign-offs without review.

## What happens next

| Step | Target time |
|---|---|
| We acknowledge your report | 3 working days |
| We confirm the problem and its severity | 10 working days |
| We fix it, or take down affected output | As fast as the severity requires |

We will keep you informed and credit you in the advisory unless you ask us not to. Privacy problems
in published output are treated as urgent: the affected output is withdrawn first and fixed after.

## Supported versions

Only the latest release and the `main` branch receive fixes.
