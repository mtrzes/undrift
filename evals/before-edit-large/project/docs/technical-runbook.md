# Technical: cut-over runbook

Part of the helpdesk migration to Relay Desk; the plan is the source of truth for dates and
decisions.

## Purpose

This runbook lists what the technical team does around the switch to Relay Desk, in order. It covers
outage reports and integration faults only; steps shared by all teams are in the master plan. Tick
each step in the team channel when it is done, with your initials.

## Two weeks before

Check that every agent on the team can sign in to the Relay Desk sandbox. Review the team's saved
replies and delete those not used in the last year. Send the list of customers with an open
escalation to the migration group. The DNS change for the support address is prepared the evening
before go-live on 15.03.2027.

## One week before

Freeze changes to rules and filters in the old inbox. Walk through the mapped tags with the
technical lead and note anything that looks wrong. Confirm the floor contacts for the first
fortnight and add them to the rota.

## The day before

Close or hand over every ticket that only needs a short answer. Export personal notes that are not
attached to a ticket, because they are not imported. Post the list of tickets still open at 17:00
in the team channel. The token rotation is not a step of this runbook; it is tracked as question
5 of the plan.

## On the day

Start in Relay Desk from the first shift. Step 1: open the view of imported tickets and check ten at
random against the old inbox. Step 2: answer the oldest waiting ticket first. Step 3: report
anything missing to a floor contact, not to the vendor.

## Checks

After the import, the number of open tickets for outage reports and integration faults must equal
the count taken the day before, give or take tickets closed in between. A difference of more than
five is reported at once. Attachments are checked on a sample of twenty tickets.

| Queue | Staffing | Hours |
|---|---|---|
| Shared queue | whole team | business hours |
| Urgent lane | two agents | at all times |

## Rollback

If Relay Desk cannot be used for more than half a day, the support manager decides whether the team
returns to the old inbox. The old inbox stays readable for this case. Replies written during a
rollback are copied into Relay Desk by the migration group afterwards.

## After the first month

Delete views nobody opened. Review the tag mapping once more and ask for changes in one batch. The
floor contacts hand their list to the technical lead and return to normal duties.

## Who to call

A floor contact first, then the technical lead, then the migration group's channel. The service desk
handles sign-in problems at any hour. The vendor is called only by the migration group.

## Access

Every agent needs the agent role and the team's group before the first shift. The technical lead
sends the list of names to the service desk and checks the result in the sandbox. Shared accounts
are not created: each person signs in as themselves.

## Saved replies

Export the team's saved replies to a sheet, one row per reply. Mark each row keep, rewrite or drop,
and hand the sheet to the migration group. Rewritten replies about outage reports and integration
faults are read by a second person before they are imported.

## Customers to tell

List the customers who write to the team more than once a week. Each of them gets a short personal
note about the new reply address a few days ahead. The note is sent from the old inbox so that it
lands in a thread they know.

## Phones and chat

The phone line and the chat widget do not change with this move. Calls about a ticket are logged on
that ticket as an internal note. If chat is busy, the widget offers the contact form, which creates
a ticket in Relay Desk.

## Handing over a shift

The outgoing agent leaves no ticket assigned to themselves without a note on its state. Tickets that
wait on the customer stay with their owner. Everything else about outage reports and integration
faults goes back to the team view at the end of the shift.
