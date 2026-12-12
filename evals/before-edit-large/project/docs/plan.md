# Helpdesk migration plan

Convention: cite an open question by its number, as in "question 2" or "Q2". An answered question
stays in the list with "Answered YYYY-MM-DD:" before its answer. A decision keeps its line under
"Decisions" and ends with "(decided YYYY-MM-DD)".

## Overview

Support moves from the old ticket inbox to Relay Desk. Every customer request gets a first reply
within 4 hours during business hours, as today. Each team has a brief, a runbook and a FAQ of its
own; this plan is the source of truth for dates, decisions and open questions. All thirteen teams
switch on one day: we plan the go-live on 15 March 2027.

## Scope

- All thirteen teams move, with their saved replies, tags and open tickets.
- Ticket archives are kept for 18 months and stay in the EU region.
- Phone support is out of scope and keeps its own tool.
- The export of old tickets is in scope; its format is question 2.
- Flagged requests go to the urgent lane, which two agents watch at all times.

## Decisions

- All teams work from one shared queue (decided 2026-11-05).
- Go-live moves from 1 March to 15 March 2027, after the vendor's delay (decided 2026-12-05).
- The urgent lane replaces every per-customer escalation rule (decided 2026-11-18).

## Open questions

1. Who is the billing contact at the vendor once the trial ends?
2. Which export format do we use for the old tickets? Answered 2026-11-12: JSON, one file per
   ticket.
3. Does weekend cover start at go-live?
4. Do agents sign in through single sign-on from the first day? Answered 2026-12-02: yes, through
   the company identity provider.
5. Who rotates the api_token of the old inbox after it is switched off?
6. Do contractors get their own agent seats?
7. Which saved replies move to Relay Desk, and who reviews them first?
8. How long do partner accounts keep read access to the old inbox?
9. Who signs off the data-protection assessment?
10. Does the customer survey move to the new satisfaction form?

## Risks

1. The vendor delivers the import tool late.
2. Agents fall back to the shared mailbox out of habit.
3. Saved replies carry outdated wording into the new system.
4. Single sign-on fails for contractors.
5. Reports from the two systems cannot be compared.
6. Customers miss the announcement and write to the old address.

## Timeline

Each row names the Monday of its week. Training ends first, and the go-live on 15 March
2027 follows it.

| Week of | Work |
|---|---|
| 2027-02-22 | Import of old tickets ends |
| 2027-03-01 | Agent training starts |
| 2027-03-08 | Agent training ends |
| 2027-03-15 | Go-live |
