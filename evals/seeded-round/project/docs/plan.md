# Helpdesk migration plan

Convention: the numbers under "Open questions" never change. A new question goes at the end, and an answered one stays
in place with "Answered YYYY-MM-DD:" before its answer. Cite one by its number, as in "question 2". A decision keeps
its line under "Decisions" and ends with "(decided YYYY-MM-DD)".

## Overview

Support moves from the old ticket inbox to Relay Desk. All teams switch on one day: we plan the go-live on 15 March
2027. Every customer request gets a first reply within 4 hours during business hours, as today.

## Scope

- All three support teams move: billing, technical and onboarding.
- Requests marked urgent go to the urgent lane, which two agents watch at all times.
- Ticket archives are kept for 18 months and stay in the EU region.
- Phone support is out of scope and keeps its own tool.

## Decisions

- All teams work from one shared queue (decided 2026-11-05).
- The urgent lane replaces every per-customer priority rule (decided 2026-11-18).
- Go-live moves from 1 March to 15 March 2027, after the vendor's delay (decided 2026-12-05).

## Open questions

1. Who is the billing contact at the vendor once the trial ends?
2. Does weekend cover start at go-live?
3. Do contractors get their own agent seats?
4. Which export format do we use for the old tickets? Answered 2026-11-12: JSON, one file per ticket.
5. Do agents sign in through single sign-on from the first day? Answered 2026-12-02: yes, through the company
   identity provider.
6. Who rotates the api_token of the old inbox after it is switched off?

## Timeline

| Week of | Work |
|---|---|
| 2027-02-22 | Import of old tickets ends |
| 2027-03-01 | Agent training starts |
| 2027-03-08 | Agent training ends |

Training ends one week before the go-live on 15 March 2027. The first-response target of 4 hours applies from that day.
