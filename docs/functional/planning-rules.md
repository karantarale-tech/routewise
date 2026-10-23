# Planning rules

The planner works with two kinds of rules. A **hard rule** is never broken. A **goal** is something the planner tries to do, weighed against the other goals.

## Hard rules

| Rule | What it means |
|---|---|
| Skills | A technician gets a job only when they have every skill the job lists. |
| Vehicle type | A job with a vehicle type goes only to a technician with that vehicle type. |
| Working that day | A technician who is on holiday, on leave, inactive, or unavailable all day gets no jobs. |
| Time window | A job with a window starts inside it. The technician waits when they arrive early. |
| Working hours | A route starts at the shift start. It ends before the shift end plus the max overtime. |
| Break | When a break is set, the route has one break that starts inside its range. The break is never in the middle of a job. |
| Max jobs | A technician never gets more jobs than their max jobs per day. |
| Road | A job with no road route from a technician's start or to their end is not planned. |
| Locks | A locked job keeps its technician. Locked jobs on one route keep their order. |
| Started jobs | A job that is On the way or In progress keeps its technician. |

When a job cannot be placed without breaking a hard rule, it goes to the **Not planned** list with a reason. See [Not planned reasons](not-planned-reasons.md).

## Goals

The planner weighs five goals. Each has a weight from 0 to 10.

| Goal | Weight name | What a higher weight does |
|---|---|---|
| Less driving | Driving | Shorter total drive time. |
| Important jobs first | Important | Dropping a job costs more, and high-priority jobs cost most to drop. |
| Avoid overtime | Overtime | Routes that run past the shift end cost more. |
| Share work evenly | Even | Routes that end much later than the average cost more. |
| Preferred technician | Preferred | A job with a preferred technician costs more on another technician's route. |

## Priority

Each job has a priority. The cost of not planning a job grows with its priority.

| Priority | Factor |
|---|---|
| Low | 1 |
| Normal | 3 |
| High | 8 |
| Urgent | 50 |

The due date raises the priority:

- On the due date, the job counts one level higher.
- After the due date, it counts two levels higher.
- A locked job counts ten times Urgent, so the planner almost never drops it.

One priority step is worth about two hours of driving. So the planner drives up to about two extra hours to keep a Normal job rather than drop it, at the default weights.

## Planning styles

A planning style is a set of the five weights.

| Style | Driving | Important | Overtime | Even | Preferred | Use it when |
|---|---|---|---|---|---|---|
| Balanced | 5 | 5 | 5 | 3 | 3 | You have no strong preference. |
| Least driving | 10 | 4 | 5 | 1 | 2 | Fuel and drive time matter most. |
| Important jobs first | 4 | 10 | 3 | 3 | 3 | Urgent jobs must never be dropped. |
| Fair workload | 5 | 5 | 6 | 10 | 3 | Everyone must finish at about the same time. |
| Custom | your values | | | | | You set the five sliders. |

## Travel times

- Travel times come from the road service, for the vehicle profile of each technician (car or truck).
- A vehicle type's speed factor scales its drive times. A factor of 1.2 means 20 % slower.
- With traffic on, drive times grow at rush hours. See [Roads, maps, and traffic](roads-maps-traffic.md).
- When the road service gives no answer for a pair, RouteWise uses a straight-line estimate and labels the plan **Partly estimated**.

## Time limit

The planner searches for a better plan until its time limit ends. By default the limit is automatic: from 10 to 120 seconds, more for bigger days. A RouteWise Manager can set a fixed limit in the settings, and a dispatcher can set one on a plan.

## The final check

After the planner finishes, RouteWise times every route again with the exact clock times, including rush hours and breaks. When a route breaks a hard rule in this check, RouteWise takes out the job that causes it. It then tries to put that job on another route. If no route can take it, the job goes to Not planned. So a published route never breaks a hard rule, unless a Manager overrode it.
