# Statuses

## Service Job

| Status | Meaning | Set by |
|---|---|---|
| Open | Not on any route. | New job, or a job taken off a route. |
| Planned | On a route that is not published. | A plan run or an edit. |
| Scheduled | On a published route. | Publish. |
| On the way | The technician is driving to it. | The technician app. |
| In progress | The technician arrived. | The technician app. |
| Done | Finished. | The technician app. |
| Could not do | The technician could not do it. A note says why. | The technician app. |
| Cancelled | Not to be done. | A person, in Desk. |

```
Open ──plan──▶ Planned ──publish──▶ Scheduled ──▶ On the way ──▶ In progress ──▶ Done
  ▲              │                     │                                     └──▶ Could not do
  └──not placed──┴─────────────────────┘
```

- Planning never sets a started or finished job back to Planned.
- When a job leaves every route, it goes back to Open, and its technician, plan, and planned times are cleared.
- Deleting a Route Plan sets its Planned and Scheduled jobs back to Open.

## Route Plan

| Status | Meaning |
|---|---|
| Draft | Made, not planned yet. |
| Planning | A plan run is in progress. Edits and Publish are refused. The plan stays in this status until the road lines are drawn. |
| Planned | Routes are ready. Not visible to technicians. |
| Failed | The last run failed. The plan shows the error. |
| Published | At least one publish happened. A full **Plan day** is refused. Use **Re-plan**. |

**Road source** on the plan:

| Value | Meaning |
|---|---|
| Roads | Every drive time and line came from the road service. |
| Times only | Times came from Google, and lines are straight because Google route lines are off. |
| Partly estimated | Some times or lines are straight-line estimates. |

## Technician Route

| Status | Meaning |
|---|---|
| Planned | Visible to dispatchers only. |
| Published | Visible to the technician. |
| Done | Reserved for a finished day. RouteWise does not set it yet. |

**Changed after publish** is on when an edit changed a published route. It goes off at the next publish.

## Stop

| Done status | Meaning |
|---|---|
| (empty) | Nothing reported. |
| On the way | The technician is driving to it. |
| Arrived | The technician is on site. |
| Done | Finished. |
| Could not do | Not done. |

A stop also shows **warnings**, such as a missed time window after a manager override.
