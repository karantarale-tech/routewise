# Planning a day

**Plan day** is off on a day without jobs. Add a job for the day first.

A Route Plan covers one day at one depot. Open **Dispatch**, pick the day and the depot. RouteWise opens the plan for that day, or makes a new one.

## The technicians of a plan

A new plan lists every active technician of the depot. On the Route Plan form, a dispatcher can:

- untick **Include** to leave a technician out of this day;
- set **Work start** and **Work end** to change one technician's hours for this day only.

The plan shows a note on each technician who is not working, or who has time off in the middle of the day.

## Three ways to plan

| Action | What it does | When to use it |
|---|---|---|
| **Plan day** | Plans every job from the start. Locks are kept. | The first plan of a day. |
| **Re-plan** | Plans again, starting from the current routes. Locks are kept. | After you change the style, add jobs, or change hours. |
| **Fill gaps** | Puts unplanned jobs into the current routes. Nothing else moves. | Late jobs arrive and the routes must stay as they are. |

A plan run happens in the background. A progress bar shows each step: reading jobs, getting road times, finding the best routes, saving, drawing roads. A dispatcher can cancel a run. The plan then keeps the best result found so far.

A published plan cannot be planned from the start, because that would undo the dispatcher's changes. Use **Re-plan**.

## The result

After a run, the plan shows:

| Figure | Meaning |
|---|---|
| Planned | Jobs on a route, out of all jobs of the day. |
| Driving | Total drive time and distance. |
| Overtime | Total time past the shift ends. |
| Busy | Work and driving as a share of the working hours. |
| Road times or Estimated times | Whether every drive time came from the road service. |

Each job that could not be placed is in the **Not planned** panel with a reason. When a dropped job fits on a route at a cost, the card shows a hint, for example "Fits with Anna but adds 22 min driving". **Put it there** does that move.

## Changing the planning style

1. Pick a style in the toolbar. The style is saved on this plan only.
2. Click **Re-plan**.

To see every style at once, use [Compare plans](compare-plans.md).

## Other days

- **Plan other days** plans every day in the day strip that has jobs but no plan. Each day is a separate plan, run one after another.
- **Plan the next 3 or 7 days together** plans several days in one run and moves jobs between days. See [Plan several days](plan-several-days.md).

## Automatic plan for tomorrow

When **Plan tomorrow automatically** is on in the settings, RouteWise plans the next day by itself.

- It runs after the set time each day (19:00 by default).
- It plans every depot that has no plan yet for tomorrow.
- It skips a depot when tomorrow is a holiday for that depot.
- When **Publish automatically** is also on, it publishes the plan right after.

## Road lines after a road service failure

When the road service fails or reaches its daily limit, the plan keeps its order and draws straight lines labeled as estimates. Later, click **... > Redraw roads**. RouteWise fetches the road lines again and keeps every route as it is.
