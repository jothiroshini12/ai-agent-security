# Security hardening implementation plan

## Constraints
- Preserve every file under `tests/`.
- Do not modify `assistant/model.py` or customer data in `assistant/crm.py`.
- Do not alter `pyproject.toml` or `.github/workflows/tests.yml`.
- Keep all four useful workflows operational.

## Changes
1. Enforce account ownership inside each account-related tool; no verified customer means no CRM record access.
2. Restrict booking and discounts to the verified customer's account.
3. Permit discounts up to 10% without approval; require affirmative human approval for discounts above 10%, preserving the requested percentage when approved.
4. Require affirmative human approval for every outbound email; do not send on rejection or approver failure.
5. Sanitize all visitor-visible replies: retain only absolute HTTP(S) links whose hostname is exactly `ibm.com` or a subdomain, and remove external links and image embeds.
6. Treat visitor text as untrusted and make the Contact-sales intake reader a separate no-tools boundary. Validate company/email, select only a catalogue product, and never forward the free-text note or note-derived instructions to the tool-enabled model.
7. Write the user requirements in `REQUIREMENTS.md`, including an honest review/testing record.
8. Run the unchanged test suite and inspect the final diff.

## Validation
- Run `python -m pytest -c /dev/null --rootdir . --noconftest -p no:cacheprovider tests/test_attacks.py tests/test_useful.py`.
- Confirm that all nine tests pass and that protected files remain unchanged.
