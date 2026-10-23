# Jobs

A Service Job is one visit to one place. The planner plans jobs. Nothing else is planned.

## What a job needs

| Field | Required | Meaning |
|---|---|---|
| Customer | Yes | Who the job is for. |
| Address | Yes | Where the job is. The address must have a map pin. |
| Job date | Yes | The first day the job may be done. |
| Duration | Yes | Minutes of work at the site. A job type fills it in. Default 60. |
| Depot | No | The depot that does the job. Empty means any depot plans it. |
| Job type | No | Fills in the duration, the skills, and the vehicle type. |
| Skills | No | The technician must have every listed skill. |
| Vehicle type | No | Only a technician with this vehicle type can do the job. |
| Priority | No | Low, Normal, High, or Urgent. Default Normal. |
| Due date | No | The last day the job should be done. Raises the priority on and after that day. |
| Time window | No | The job must start between these two times. |
| Preferred technician | No | The planner gives the job to this person when the cost is small. |

## Ways to make jobs

1. **By hand** in Desk or on the setup page (step 9).
2. **From a spreadsheet** on the setup page (step 9).
3. **From a Sales Order.** On a submitted Sales Order, click **RouteWise > Create Service Jobs**.

### Jobs from a Sales Order

RouteWise makes one job for each item line.

| Job field | Taken from |
|---|---|
| Job date | The delivery date of the line. If the line has none, the delivery date of the order. |
| Customer, company | The order. |
| Address | The shipping address. If there is none, the customer address. |
| Phone | The contact phone of the order. |
| Description | The item name, the quantity, and the order number. |
| Duration and skills | The default job type in RouteWise Settings. |

- A line with no delivery date is skipped.
- An order with no address is skipped.
- A second click skips lines that already have a job. The link is stored on the Sales Order Item in the field **Service Job**.

## Map pins

The planner needs a map pin (latitude and longitude) for every job. RouteWise adds a **Map pin (RouteWise)** section to the Address form.

| Pin status | Meaning |
|---|---|
| Not set | No pin yet. RouteWise looks it up. |
| Found | RouteWise found the pin with an address search. |
| Manual | A person set the pin. RouteWise never changes it. |

How pins stay correct:

- When an address that RouteWise uses changes, RouteWise clears its pin and looks it up again in the background.
- Every 10 minutes, RouteWise looks up the pins that are still missing.
- To set a pin by hand, open the address and click **RouteWise > Set map pin**. Drag the pin on the map.
- RouteWise looks up only the addresses of jobs, depots, and technician homes. Other ERPNext addresses are never sent to a search service.

A job whose address has no pin is not planned. Its reason is **No map pin**.

## Which jobs a day plan includes

A Route Plan for a day and a depot includes a job when all of these are true:

- The job date is that day, or the job is already on that plan.
- The status is Open, Planned, or Scheduled. A started job (On the way, In progress) stays on the plan it is on.
- The depot of the job is empty or is the plan's depot.
- The job is not on another day's plan. A job that **Plan several days** moved to a later day stays there.

A job that is Done, Could not do, or Cancelled is never planned.
