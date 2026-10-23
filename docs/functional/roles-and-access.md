# Roles and access

RouteWise adds three roles. The install step creates them.

| Role | Desk access | Purpose |
|---|---|---|
| RouteWise Manager | Yes | Runs the setup and changes settings. Can override a rule on the Dispatch screen. |
| RouteWise Dispatcher | Yes | Plans days, edits plans, publishes them. |
| RouteWise Technician | No | Uses the phone app only. |

A System Manager can do everything a RouteWise Manager can do.

## What each role can do

| Record | Manager | Dispatcher | Technician |
|---|---|---|---|
| RouteWise Settings | Read, change | Read | None |
| Depot, Skill, Job Type, Vehicle Type | Full | Read | None |
| Technician, Unavailability | Full | Read, change, create | None |
| Service Job | Full | Read, change, create | Read own published jobs |
| Route Plan | Full | Read, change, create | None |
| Technician Route | Full | Read, change, create | Read own published route |
| Route Plan Snapshot (undo history) | Read, delete | Read | None |

RouteWise also gives Managers and Dispatchers the ERPNext access they need:

- Address: read, change, create.
- Customer, Sales Order, Holiday List, Employee, Warehouse, Item: read.

## Rules for technicians

- A technician sees a route only after it is published. A route that is only planned stays hidden.
- A technician sees only their own route, and only the jobs on it.
- A technician can change only the status of the stops on their own route. They cannot move jobs.

## Rules for overrides

When a dispatcher moves a job and the move breaks a hard rule, RouteWise refuses the move. A RouteWise Manager can then click **Do it anyway**. RouteWise saves the move and adds a comment to the Route Plan that names the broken rules.

## Setup and settings

Only a RouteWise Manager or a System Manager can open the setup page or change RouteWise Settings. A Dispatcher can read the settings.
