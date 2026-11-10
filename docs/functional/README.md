# RouteWise: functional documentation

## What RouteWise does

A field-service company sends technicians to customer sites. Each morning, someone must decide which technician does which job, and in which order. RouteWise makes that decision.

RouteWise runs inside ERPNext. It does these things:

1. It collects the jobs for a day, the technicians who work that day, and their hours.
2. It gets real driving times between every pair of places from a road service.
3. It gives each job to a technician who has the skills and the vehicle for it.
4. It puts each technician's jobs in an order that keeps the rules and drives the least.
5. It draws each route on a map, on real roads.
6. It lets a dispatcher change the result by drag and drop. Every change is checked against the rules.
7. It publishes the routes to the technicians' phones and emails them a route sheet.
8. It records what the technicians do during the day, with photos and a signature as proof.
9. It tells customers when the technician comes, and gives them a page to follow the visit.
10. It shows what was planned against what happened.

The planner is Google OR-Tools, a free optimization library. It runs on the ERPNext server. No data goes to an outside planning service.

## Who uses it

| Person | Screen | What they do |
|---|---|---|
| RouteWise Manager | Setup page, RouteWise Settings | Configures RouteWise once, and changes settings later |
| RouteWise Dispatcher | Dispatch screen | Plans days, changes plans, publishes them |
| RouteWise Technician | Technician app on the phone | Follows the route and reports progress |

See [Roles and access](roles-and-access.md).

## Terms

RouteWise uses these words with one meaning each.

| Term | Meaning |
|---|---|
| Service Job | One visit to one place for one piece of work. Also called a job. |
| Job date | The first day a job may be done. |
| Due date | The last day a job should be done. Optional. |
| Time window | The hours in which the job must start. Optional. |
| Duration | How long the work at the site takes, in minutes. |
| Skill | Something a technician can do, such as "Gas" or "Roof". A job lists the skills it needs. |
| Vehicle Type | A kind of vehicle, a car or a truck. A truck gets truck road times. |
| Depot | The place where technicians start and end the day, unless they start from home. |
| Technician | A person who does jobs. Linked to an ERPNext User for the phone app. |
| Route Plan | The plan for one day at one depot. There is one Route Plan per depot and day. |
| Technician Route | One technician's route in a Route Plan: the ordered stops with times. |
| Stop | One point on a route: start, job, break, or end. |
| Not planned | A job the planner could not place, with a reason. |
| Lock | A job that keeps its technician and its order when the day is planned again. |
| Publish | Making the routes of a plan visible to the technicians. |
| Planning style | A preset that tells the planner what matters most. |
| Road service | The service that gives driving times and road lines. |
| Estimate | A straight-line driving time, used only when the road service gives no answer. Always labeled "estimate". |

## Pages in this part

- [Roles and access](roles-and-access.md)
- [Setup](setup.md)
- [Jobs](jobs.md)
- [Planning rules](planning-rules.md)
- [Planning a day](planning-a-day.md)
- [Compare plans](compare-plans.md)
- [Plan several days](plan-several-days.md)
- [Dispatch and editing](dispatch-and-editing.md)
- [Publishing and the technician app](publishing-and-technician-app.md)
- [Statuses](statuses.md)
- [Not planned reasons](not-planned-reasons.md)
- [Roads, maps, and traffic](roads-maps-traffic.md)
- [Customer updates, proof of service, live position and insights](customers-proof-insights.md)
- [Limits](limits.md)
