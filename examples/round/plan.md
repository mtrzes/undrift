# Billing migration plan

Convention: the numbers under "Open questions" never change. A new one goes at the end, and an answered one stays in
place with "Answered YYYY-MM-DD:" before its answer. Cite one by its number, as in "question 2".

## Overview

Invoicing moves to the new provider in one cut-over. Invoices are paid within 30 days, as today. The cut-over date is
settled (question 2); the refund window is still open (question 1).

## Decisions

- One payment provider only (decided 2026-12-01).
- Launch to ten percent of customers first.

## Open questions

1. Does the refund window stay at 14 days after the cut-over?
2. What is the cut-over date? Answered 2026-11-03: the 14th of January.
3. Who rotates the webhook_secret once the old provider is switched off?

## Terms

The payment deadline of 30 days applies to every invoice issued after the cut-over.
