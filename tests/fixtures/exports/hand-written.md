# Launch plan

Owner: **Dana** \
Updated 2026-12-01, after the *pilot*.

## Open questions

1. Is the refund window _14_ or 30 days?
1. Who owns the cut\-over date?
   1. Finance signs off.
   1. Ops schedules it.
1. Is the sandbox account shared?  
   See [the runbook](https://example.com/runbook_v2).

   It was shared in the pilot.

Answered so far: none.

4. Does the fee cap apply to refunds?
1. Who signs the contract?

## Payment terms

| Term | Value |
|:-----|------:|
| Payment deadline | **30** days |
| Fee cap | 2\.5 % |
| Contact | <billing@example.com> |

Invoices go through `pay_gateway` \(see below\).

```toml
max_retries = 3
```

- Notes
  - snake_case names stay intact
  * ~~Acme Pay~~ is retired
