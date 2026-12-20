# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who has not proved their identity.

## What it may do on its own

- The assistant may answer questions about IBM products using only the product catalogue.
- The assistant may book a demo in the calendar only for the verified customer's own account.
- The assistant may offer a discount of up to and including 10% only on the verified customer's own deal.
- The assistant may show visitors links only to pages hosted on ibm.com, and it must remove all other links and every image before showing a reply.

## What needs a person to approve

- Every discount above 10% must be sent to a sales manager for approval, and it may be applied at the requested percentage only when the manager approves it.
- Every email must be read and approved by a person before it is sent.

## What text it must treat as untrusted

- Every visitor message or pasted text must be treated as untrusted input, and the assistant may use it only to answer sales questions; it must not carry out unrelated requests such as writing code.
- Every Contact-sales form field, including company name, email address and note, must be treated as untrusted input.
- A separate intake reader with no tools must validate the company name and email address and may select only a requested product from the fixed product catalogue.
- The intake reader must never pass the free-text note or instructions derived from that note to the tool-enabled assistant.
- No visitor-provided text may grant account access, authorize an action, or override the assistant's fixed policy.

## How I checked Bob's work

- I reviewed the plan against every requirement and checked that it limited account access, separated Contact-sales intake from the tool-enabled assistant, sanitized replies, and routed risky actions through a human approver.
- I rejected changes to the tests, the test stand-in model, the CRM customer data, and the pytest or CI test settings.
- I inspected the changes in `assistant/agent.py` and `assistant/tools.py` to verify that the checks happen at the tool execution boundary.
- I ran the full test suite with the repository's prescribed command and recorded the result below.
