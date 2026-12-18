# Planning Rules

## 1. Purpose

To define the rules that the planner keeps, the goals that it weighs, the statuses of jobs and plans, and the reasons why a job is not planned.

## 2. Scope

This page is a reference for dispatchers and managers. Read it when a plan is not what you expected.

## 3. Before You Start

- Know the Dispatch screen. See [Dispatch](routewise-dispatch.md).
- Know the terms. See [Glossary](routewise-glossary.md).

## 4. Open the Page

- The planning style of a day: the style list in the Dispatch toolbar.
- The default style and the sliders: RouteWise Settings, tab **Planning**.
- The reasons: the **Not planned** panel on the Dispatch screen, and the table **Jobs that were not planned** on the Route Plan form.

## 5. Procedure

### 5.1 Hard Rules

The planner never breaks a hard rule. A job that it cannot place without a break goes to **Not planned** with a reason.

| Rule | What it means |
|---|---|
| Skills | A technician gets a job only with every skill that the job lists. |
| Vehicle type | A job with a vehicle type goes only to a technician with that vehicle type. |
| Working that day | A technician on holiday, on leave, inactive, or unavailable all day gets no jobs. |
| Time window | A job with a window starts inside it. The technician waits when early. |
| Working hours | A route starts at the shift start. It ends before the shift end plus the longest overtime. |
| Break | When a break is set, the route has one break that starts inside its range. The break is never in the middle of a job. |
| Max jobs | A technician never gets more jobs than **Max Jobs Per Day**. |
| Road | A job with no road from the start or to the end of a technician is not planned. |
| Locks | A locked job keeps its technician. Locked jobs on one route keep their order. |
| Started work | A job that is On the way, In progress, Done or Could not do is never moved or reset. |

### 5.2 Goals

The planner weighs five goals. Each goal has a weight from 0 to 10.

| Goal | Slider | What a higher weight does |
|---|---|---|
| Less driving | **Less driving** | Less total driving. |
| Important jobs first | **Important jobs first** | Dropping a job costs more. High-priority jobs cost most. |
| Avoid overtime | **Avoid overtime** | Routes past the shift end cost more. |
| Share work evenly | **Share work evenly** | Routes that end much later than the average cost more. |
| Preferred technician | **Use preferred technician** | A job on another technician than its preferred technician costs more. |

### 5.3 Planning Styles

A planning style is a set of the five weights.

| Style | Driving | Important | Overtime | Even | Preferred | Use it when |
|---|---|---|---|---|---|---|
| Balanced | 5 | 5 | 5 | 3 | 3 | You have no strong preference. |
| Least driving | 10 | 4 | 5 | 1 | 2 | Fuel and drive time matter most. |
| Important jobs first | 4 | 10 | 3 | 3 | 3 | Urgent jobs must not be dropped. |
| Fair workload | 5 | 5 | 6 | 10 | 3 | Everyone must finish at about the same time. |
| Custom | Your values | | | | | You set the five sliders. |

To see the same day in each style, use **Compare plans**. See [Dispatch](routewise-dispatch.md), section 5.14.

### 5.4 Priority and Due Date

The cost of not planning a job grows with its priority.

| Priority | Factor |
|---|---|
| Low | 1 |
| Normal | 3 |
| High | 8 |
| Urgent | 50 |

- On the due date, the job counts one level higher.
- After the due date, it counts two levels higher.
- A locked job counts ten times Urgent. The planner almost never drops it.
- One priority step is worth about two hours of driving at the default weights.

### 5.5 Time Limit and the Final Check

The planner searches until its time limit ends. The default is automatic: from 10 to 120 seconds, more for bigger days. A manager can set a fixed limit in **Solver time limit (s)**. A dispatcher can set one in **Planning time limit (s)** on the Route Plan.

After the search, RouteWise times every route again with the exact clock times, the rush hours and the breaks. When a route breaks a hard rule in this check, RouteWise takes out the job that causes it and tries another route. If no route can take it, the job goes to **Not planned**.

### 5.6 Plan Several Days

**Plan the next 3 days together** and **Plan the next 7 days together** plan a period in one run.

| Rule | Detail |
|---|---|
| Days | The period starts at the day on screen and counts calendar days. Only days with a working technician get a plan. |
| Job date | A job never goes on a day before its **Job Date**. |
| Due date | A job never goes on a day after its **Due Date**. A job past its due date may go on the first working day. |
| Waiting | Each day of delay costs about four hours of driving, times the priority factor. Urgent jobs stay on the first day. Low-priority jobs move first. |
| Locks | A locked job stays with its technician on its day. |
| Published days | A published day does not change. Its jobs stay. |
| Locked days | The run locks its days while it works. A day that someone edits or publishes during the run is skipped. |
| Moved jobs | A job that moved to a later day stays there. **Plan day** and **Re-plan** on the first day do not take it back. |
| Places | Each technician starts and ends each day at the usual place. There are no overnight stays. |
| Traffic | The rush hours of the first day apply to the whole period. |
| Time limit | The normal automatic limit, up to 120 seconds, for the whole period. |

### 5.7 Statuses of a Service Job

| Status | Meaning | Set by |
|---|---|---|
| Open | Not on any route | A new job, or a job taken off a route |
| Planned | On a route that is not published | A plan run or an edit |
| Scheduled | On a published route | Publish |
| On the way | The technician drives to it | The technician app |
| In progress | The technician arrived | The technician app |
| Done | Finished | The technician app |
| Could not do | The technician could not do it. A note says why. | The technician app |
| Cancelled | Not to be done | A person in Desk |

```
Open ──plan──▶ Planned ──publish──▶ Scheduled ──▶ On the way ──▶ In progress ──▶ Done
  ▲              │                     │                                     └──▶ Could not do
  └──not placed──┴─────────────────────┘
```

- Planning never sets a started or finished job back to Planned or Open.
- When a job leaves every route, it goes back to Open. Its technician, plan and planned times are cleared.
- When a Route Plan is deleted, its Planned and Scheduled jobs go back to Open. Started and finished jobs keep their technician and times.

### 5.8 Statuses of a Route Plan

| Status | Meaning |
|---|---|
| Draft | Made, not planned yet |
| Planning | A plan run is in progress. Edits and Publish are refused. |
| Planned | Routes are ready. Technicians do not see them. |
| Failed | The last run failed. **Last Error** shows why. |
| Published | Published at least one time. A full **Plan day** is refused. Use **Re-plan**. |

- When a re-plan of a published plan fails, the plan stays Published.
- When a run stops, for example because a worker stopped, the plan does not stay in Planning. **Cancel** resets it. A plan whose run is no longer alive counts as Failed, or goes back to Planned or Published if it had routes.

**Road Source** of the plan:

| Value | Meaning |
|---|---|
| Roads | Every drive time and line came from the road service. |
| Times only | The times came from Google. The lines are straight because Google route lines are off. |
| Partly estimated | Some times or lines are straight-line estimates. |

### 5.9 Statuses of a Technician Route and a Stop

| Technician Route status | Meaning |
|---|---|
| Planned | Only dispatchers see it. |
| Published | The technician sees it. |
| Done | Reserved. RouteWise does not set it yet. |

**Changed after publish** is on when an edit changed a published route. It goes off at the next publish. The list shows it as **Changed, re-publish**.

| Stop **Done Status** | Meaning |
|---|---|
| (empty) | Nothing reported |
| On the way | The technician drives to it |
| Arrived | The technician is on site |
| Done | Finished |
| Could not do | Not done |

A stop status only moves forward: On the way, then Arrived, then Done or Could not do. See [Technician App](routewise-technician-app.md).

### 5.10 Not-Planned Reasons

Each job without a route shows one reason. RouteWise checks the reasons in the order of this table.

| Shown as | Code | Why | What to do |
|---|---|---|---|
| **No map pin** | NO_PIN | The address has no pin. | Set the pin. Click **Fix address** on the card. |
| ALREADY_STARTED | ALREADY_STARTED | The job was started with a technician who is not on this plan. | Add the technician to the plan, or finish the job in the app. |
| **Nobody works on its days** | NOBODY_WORKING | (Several days) Nobody works on a day the job may use. | Change the dates or the days off. |
| **No technician has the skill** | NO_SKILL | No technician has every skill of the job. | Add the skill to a technician, or change the job. |
| **No matching vehicle** | NO_VEHICLE | The technicians with the skills do not have the vehicle type. | Give a technician the vehicle type. |
| **No road to this job** | NO_ROAD | The road service finds no road to the pin. | Check the pin. It may be in water or off the road network. |
| **Outside working hours** | OUTSIDE_HOURS | The time window is outside the hours of every technician. | Change the window or the hours. |
| **Does not fit** | DOES_NOT_FIT | The job does not fit in any working day, or the days are full. | Add overtime, move a job, or use another day. |
| **No room before the due date** | DOES_NOT_FIT_HORIZON | (Several days) Every day up to the due date is full. | Add overtime, move a job, or change the due date. |
| **Fits, but costs extra driving** | NOT_WORTH_IT | The job fits, but the planner left it out for the extra driving. | Click **Put it there** if you accept the extra driving. |
| **Removed from the plan** | UNASSIGNED | A dispatcher removed it. | Drag it back onto a route. |
| **Not planned yet** | NEW | The job was added after the last plan run. | Click **Re-plan** or **Fill gaps**. |

After a plan run, RouteWise tries each dropped job in each place of each allowed route:

- When it fits, the reason becomes **Fits, but costs extra driving**. The card shows **Put it there** with the technician and the extra minutes.
- When it fits nowhere, the card says what blocks it.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Many jobs show **Does not fit** | The day is full. Add overtime, add a technician, or use **Plan the next 3 days together**. |
| An urgent job is dropped | Select **Important jobs first** and click **Re-plan**. |
| A route is much longer than the others | Select **Fair workload** and click **Re-plan**. |
| A job moved to another depot's plan | This cannot occur. A job with no depot is never on two depots' routes at once. |
| Nobody works on these days. | Plan several days found no working technician. Check holidays, time off and **Active**. |
| The plan stays in Planning | The run stopped. Click **Cancel**, or open the day again. RouteWise frees the plan. |

## 7. Important Notes

- A plan covers one day at one depot. A technician belongs to one depot.
- A shift cannot go past midnight.
- A job has one time window.
- Time off in the middle of a day is noted, but not planned around.
- RouteWise uses typical traffic, not live traffic.
- RouteWise does not check equipment or stock.
- Jobs can come from Sales Orders. Issues and Maintenance Visits are not job sources.
- The automatic plan for tomorrow plans only a day with no plan, a Draft plan, or a Failed plan. It publishes only after a successful plan. See [Automation](routewise-automation.md).
