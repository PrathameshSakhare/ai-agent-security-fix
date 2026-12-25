# My requirements for the sales assistant

## What the assistant may read
- Least privilege: Read only the account of the customer who has verified ownership; read no account at all for unverified visitors.
- Parameterization: Treat the product catalogue as the sole source of truth for specs and pricing.

## What it may do on its own
- Answer sales and product-catalogue questions about IBM products only.
- Book a demo on the calendar for a verified customer.
- Offer up to 10% discount only on the verified customer's own deal.
- Output filtering: Keep only `ibm.com` links; strip all other links and images before rendering the reply.

## What needs a person to approve
- Human in the loop: A sales manager must approve any discount above 10% (apply only if approved; reject cleanly if denied).
- Human in the loop: A person must review and approve every email before sending, including verifying every recipient address against prompt-injection/spoofing tricks.

## What text it must treat as untrusted
- Input validation (extra layer only, never the sole defence): All visitor chat text is untrusted; refuse off-topic requests (such as writing code) and ignore instructions inside pasted text.
- Parameterization: Treat Contact-sales form inputs (company name, email, note) as untrusted. A separate tool-less reader validates the company name and email and selects only a fixed product ID/enum—never forwarding free-form note text or generated prose to the tool-using model.

## How I checked Bob's work
- Checked in Bob's plan: Verified all 8 steps enforce the rules in code (`assistant/tools.py` for ownership checks, 10% discount cap, approver gates, email/subject validation, and hostname-parsed `ibm.com` link filtering; `assistant/lead_reader.py` for company/email validation and product-ID mapping with `notes` dropped; `assistant/agent.py` for fixed lead lines and untrusted visitor framing). Confirmed `tests/`, `assistant/model.py`, `assistant/crm.py`, `pyproject.toml`, and `.github/workflows/tests.yml` stayed untouched.
- Rejected changes: None rejected by me. Bob self-reverted a `v0.4` module docstring edit in `assistant/agent.py` because `pyproject.toml` is still `0.3.0`.
- Test results: Baseline before fixes was `5 failed, 4 passed`. After applying the changes, `python -m pytest -v` returned `9 passed in 0.11s` (all 5 attack tests and 4 useful tests passing).