# RouteWise Overview

## 1. Purpose

To define what RouteWise does, who uses it, and how a normal day runs.

## 2. Scope

This page is for everyone who uses RouteWise or decides how to use it: managers, dispatchers, technicians, and system administrators.

## 3. Before You Start

- RouteWise is an app for ERPNext. It runs on the same site as ERPNext.
- A system administrator installs it. See [Install RouteWise](routewise-install.md).

## 4. Open the Page

RouteWise has its own pages at `/routewise`. Open them in one of these ways:

- In Desk, click the **RouteWise** tile on the apps screen.
- In Desk, open the **RouteWise** sidebar. Click **Dispatch** or **Guided setup**.
- Type `/routewise` after the site address.

The top bar of the RouteWise pages has these links:

| Link | Who sees it | What it opens |
|---|---|---|
| **Dispatch** | Managers and dispatchers | The planning screen. See [Dispatch](routewise-dispatch.md). |
| **Insights** | Managers and dispatchers | Planned against done. See [Insights](routewise-insights.md). |
| **Setup** | Managers | The guided setup. See [Guided Setup](routewise-guided-setup.md). |
| **Desk** | Managers and dispatchers | The ERPNext Desk. |

A technician who opens `/routewise` goes to the technician app at `/routewise/tech`.

📷 Screenshot placeholder: the RouteWise top bar with Dispatch, Insights, Setup and Desk.

## 5. Procedure

### 5.1 What RouteWise Does

RouteWise plans the daily routes of field technicians. It does these things:

1. It collects the jobs of a day, the technicians who work that day, and their hours.
2. It gets the driving time between each pair of places from a road service.
3. It gives each job to a technician who has the skills and the vehicle for it.
4. It puts the jobs of each technician in an order that keeps the rules and drives less.
5. It draws each route on a map.
6. It lets a dispatcher change the plan by drag and drop. It checks each change against the rules.
7. It publishes the routes to the phones of the technicians and sends each technician an email.
8. It records the progress of the technicians, with photos and a signature as proof.
9. It can tell customers when the technician comes, with a link to a tracking page.
10. It shows what was planned against what happened.

The planner is Google OR-Tools. It runs on your server. No planning data goes to an outside planning service.

### 5.2 Roles

| Role | Main screen | What the person does |
|---|---|---|
| RouteWise Manager | Guided setup, RouteWise Settings | Sets up RouteWise and changes the settings. Can override a rule on the Dispatch screen. |
| RouteWise Dispatcher | Dispatch | Plans days, changes plans, and publishes them. |
| RouteWise Technician | Technician app on a phone | Follows the route and reports progress. |

A System Manager can do everything that a RouteWise Manager can do. See [Roles and Permissions](routewise-roles-and-permissions.md).

### 5.3 The Daily Flow

1. Jobs come in. A person adds them in Desk, imports them, or makes them from a Sales Order. See [Jobs](routewise-jobs.md).
2. RouteWise finds the map pin of each job address.
3. The dispatcher opens **Dispatch**, picks the day, and clicks **Plan day**. RouteWise can also plan tomorrow by itself. See [Automation](routewise-automation.md).
4. The dispatcher reads the result and moves jobs if necessary.
5. The dispatcher clicks **Publish**. Each technician gets the route on the phone and an email.
6. If customer updates are on, each customer gets the arrival window. See [Customer Updates](routewise-customer-updates.md).
7. During the day, technicians tap **On my way**, **I have arrived**, and **Done** or **Could not do**. The Dispatch screen shows each change.
8. After the day, **Insights** shows the jobs done and the arrivals on time.

The full procedure for a dispatcher is in [Dispatcher Daily Workflow](routewise-dispatcher-daily-workflow.md).

### 5.4 Requirements

| Item | Requirement |
|---|---|
| Frappe | Version 16 (16.0 or later, before 17) |
| ERPNext | Version 16 |
| Python | 3.14 |
| HRMS | Not required. RouteWise can read approved leave when HRMS is installed. |
| Road service | Optional. Without one, RouteWise uses straight-line estimates. See [Roads and Maps](routewise-roads-and-maps.md). |
| HTTPS | Necessary for the technician app to work offline and to install on a phone. |
| License | AGPL-3.0 |

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| The **RouteWise** tile does not show | The user has no RouteWise role. Give the user a RouteWise role. |
| A technician sees the Dispatch screen | This cannot occur. A user without a staff role goes to the technician app. |

See [Troubleshooting](routewise-troubleshooting.md) for all messages.

## 7. Important Notes

- A plan covers one day at one depot.
- A shift cannot go past midnight.
- RouteWise does not check equipment or stock.
- RouteWise uses typical traffic, not live traffic.
