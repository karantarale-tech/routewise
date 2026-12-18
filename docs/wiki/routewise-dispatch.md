# Dispatch

## 1. Purpose

To define how to use the Dispatch screen to plan a day, change the plan, and publish it.

## 2. Scope

RouteWise Dispatchers and RouteWise Managers use this screen each day.

## 3. Before You Start

- The guided setup is complete. See [Guided Setup](routewise-guided-setup.md).
- The day has jobs with map pins. See [Jobs](routewise-jobs.md).
- A background worker runs. A plan run is a background job.

## 4. Open the Page

Open the Dispatch screen in one of these ways:

- Click **Dispatch** in the RouteWise top bar, or open `/routewise/dispatch`.
- In Desk, click **Dispatch** in the RouteWise sidebar.
- On a Route Plan form, click **Open in Dispatch**.
- On a Service Job form, click **RouteWise > Show on map**. The job opens on its day.
- On a Technician Route form, click **Show on map**. The route of the technician is in focus.

The screen shows one plan: one day at one depot. If the plan does not exist, RouteWise makes a Draft plan. If the site has no depot, the screen shows **Set up your first depot** and **Open guided setup**.

The screen has these parts:

| Part | What it shows |
|---|---|
| Toolbar | Day, depot, planning style, search, undo and redo, the plan buttons, and the **...** menu |
| Day strip | 14 days. Each day shows its jobs, how full it is, and the state of its plan. |
| Figures bar | **Planned**, **Driving**, **Overtime**, **Busy**, the plan state, **Traffic**, and **Road times** or **Estimated times**. During a run, it shows the progress bar. |
| Technician list (left) | One list for each technician, with the stops in order |
| Map (center) | One color for each technician. A dashed line is an estimate. |
| Not planned panel (right) | The jobs without a route, grouped by reason |
| Timeline (bottom) | One row for each technician, with working hours, overtime, rush hours, drives, jobs and breaks. It shows after the first plan. |

On a screen narrower than 1180 pixels, the screen shows one pane at a time. Use the tabs **Map**, **Technicians**, **Not planned** and **Timeline**.

📷 Screenshot placeholder: the Dispatch screen with the toolbar, the day strip, the map, both side panels and the timeline.

## 5. Procedure

### 5.1 Pick the Day and the Depot

1. Click the left or right arrow next to the date to go to the previous or next day.
2. You can also click a day in the day strip.
3. If the site has more than one depot, select the depot in the toolbar.

### 5.2 Read the Day Strip

The day strip shows 14 days from a Monday. On a narrow screen it shows 7 days.

| Item | Meaning |
|---|---|
| **Previous weeks**, **Next weeks** arrows | Move the strip by 7 days. |
| **Today** | Opens today. |
| Number under the day | The jobs of the day. **Off** means a holiday of the depot. |
| Bar | Job hours against technician hours. Green: below 85 %. Amber: 85 % or more. Red: 100 % or more. |
| Dot | The plan state. Green: Published. Blue: Planned, not published. Amber: Planning now. Red: Planning failed. Gray: Not planned yet. |

To hide or show the strip, click **...** > **Day strip**.

### 5.3 Plan the Day

1. Pick the day.
2. Click **Plan day**. The button is off on a day with no jobs.
3. Wait. The figures bar shows each phase: **Reading jobs**, **Getting road times**, **Finding the best routes**, **Saving the plan**, **Drawing roads**.
4. Read the message, for example "Planned 18 of 20 jobs".

To stop a run, click **Cancel**. The plan then keeps the best result found so far.

After the first plan, the toolbar shows **Re-plan** and **Publish** in place of **Plan day**.

### 5.4 Read the Result

1. Read the figures bar: **Planned** (jobs on a route, out of all jobs), **Driving**, **Overtime**, and **Busy** (work and driving as a share of the working hours).
2. Read **Road times** or **Estimated times**. **Estimated times** means that some times are straight-line estimates.
3. Click a technician in the list to see only that route on the map.
4. Read the **Not planned** panel. Each card gives the reason. See [Planning Rules](routewise-planning-rules.md).
5. Click a job to open its job card.

### 5.5 Use the Job Card

The job card shows the customer, the job number, the job type, the priority, **Technician**, **Arrives**, **Window**, **Progress**, **Skills** and **Warning**.

| Action | What it does |
|---|---|
| **Lock** / **Unlock** | Keeps the job with its technician and in its order when you click **Re-plan**, or removes the lock. |
| **Remove** | Takes the job off the route. It goes to **Not planned** with the reason **Removed from the plan**. |
| **Move to…** | Moves the job to the selected technician, at the best place. |
| **Tracking link** | Copies the link of the customer tracking page. The link is saved and stays the same. |
| **Open** | Opens the Service Job in Desk. |
| Phone icon | Calls the contact phone. |

While a plan run is in progress, the job card shows no actions.

### 5.6 Change the Plan

| Change | How |
|---|---|
| Move a job | Drag it to another technician in the list, on the timeline, or onto a route on the map. |
| Change the order | Drag it inside the list of one technician. |
| Move many jobs | Hold Shift and drag a box on the map. Then drag one of the selected jobs. |
| Put a not-planned job in the best place | Click **Put it there** on its card. The card shows the technician and the extra minutes. |
| Remove a job | Drag it to the **Not planned** panel, or click **Remove** on the job card. |
| Lock or unlock | Click the lock in the technician list, or use the job card. |
| Undo or redo | Click the arrows in the toolbar, or press Ctrl+Z or Ctrl+Shift+Z. |

While you drag a job onto a route on the map, the map shows where it fits best.

After each change, RouteWise does these things:

1. It times the changed routes again.
2. It checks every hard rule.
3. If a rule breaks, it refuses the change and shows "Not possible:" and the reason.
4. It saves the routes and locks each moved job to its new technician.
5. It saves an undo step.
6. It tells every other open Dispatch screen of this plan to reload.

A message at the bottom shows the change, for example "Moved 1 job to (technician) (+12 min driving)". Click **Undo** in the message to go back.

### 5.7 Override a Rule

1. Make the change. RouteWise refuses it.
2. If you are a RouteWise Manager, the dialog **This breaks a rule** opens.
3. Click **Do it anyway**.

RouteWise saves the change and adds a comment to the Route Plan that names the broken rules. No role can move a job that a technician started or finished to another technician.

### 5.8 Use the Timeline

- The legend shows **Working hours**, **Overtime** and **Rush hour**.
- Drag a job to another row or another time to move it.
- Click a technician name to focus that technician.
- Click the arrow on the right to make the timeline taller or smaller.
- To hide or show the timeline, click **...** > **Timeline**.

### 5.9 See Where Everyone Is

1. Click **Where is everyone?** on the map.
2. Move the slider through the day, from 06:00 to 21:00.
3. Read the dots. Each dot shows where a technician is planned to be at that time.
4. Click the button again to turn it off.

When the slider is off, the map shows the live position of each technician who has the app open today. See [Technician App](routewise-technician-app.md).

### 5.10 Use the Map Buttons

| Button | What it does |
|---|---|
| **Full map** | Hides the panels. Press F to switch. |
| **Fit all routes** | Zooms the map to show every route. |

### 5.11 Re-plan

1. Change the planning style in the toolbar, add jobs, or change hours.
2. Click **Re-plan**.

**Re-plan** starts from the current routes. Locked jobs keep their technician and their order. A message "Style saved. Click Re-plan to apply it." shows after a style change.

### 5.12 Publish

1. Check the plan.
2. Click **Publish**.
3. Read the message, for example "Published 4 routes".

Publish does these things:

1. Each new or changed route becomes Published.
2. Each Planned job on those routes becomes Scheduled.
3. Each technician with a login gets an email with the route sheet as a PDF, when PDF printing works.
4. The open app of each technician shows that the route changed.
5. If customer updates are on, each customer gets the arrival window. See [Customer Updates](routewise-customer-updates.md).

After you publish, a change marks the route as changed. The toolbar shows **Re-publish**. Click it to send the changed routes. The others stay as they are.

### 5.13 Use the More Menu

Click **...** in the toolbar.

| Item | Shows when | What it does |
|---|---|---|
| **Fill gaps (keep everything else)** | The plan has routes | Puts not-planned jobs into the current routes. Nothing else moves. |
| **Compare plans (try every style)** | The plan has routes | Plans the day in each style and shows the results side by side. See section 5.14. |
| **Unlock all jobs** | The plan has routes | Removes every lock of the plan. |
| **Redraw roads (travel times were estimated)** | The plan shows Partly estimated | Gets the road lines again. Keeps every route as it is. |
| **Plan the (n) other days with jobs** | Always. Off when no other day needs a plan. | Plans each other day in the day strip that has jobs and no plan, or a Draft or Failed plan. |
| **Plan the next 3 days together** | Always | Plans 3 days from this day in one run. See section 5.15. |
| **Plan the next 7 days together** | Always | Plans 7 days from this day in one run. |
| **Day strip** | Always | Shows or hides the day strip. |
| **Timeline** | Always | Shows or hides the timeline. |
| **Keyboard shortcuts** | Always | Shows the shortcuts. |

### 5.14 Compare Plans

1. Click **...** > **Compare plans (try every style)**.
2. Wait. RouteWise plans the day in Balanced, Least driving, Important jobs first and Fair workload, at the same time.
3. Read the cards. Each card shows **Jobs planned**, **Not planned**, **Driving**, **Overtime** and **Busiest vs. least busy**, with the change against the current plan.
4. Click **Use this plan** on the card that you want.

Nothing changes until you click **Use this plan**. Styles that give the same routes share one card. Applying a card is an edit: you can undo it. The results stay for one hour. If someone changes the plan in the meantime, the card is refused. Compare again.

### 5.15 Plan Several Days

Use this when one day has more work than it can hold.

1. Open the first day of the period.
2. Click **...** > **Plan the next 3 days together** or **Plan the next 7 days together**.
3. Wait for the message "Planned (n) days together".
4. Open each day and check it.
5. Publish each day when it is ready.

A job that does not fit moves to a later day with room. It never moves before its **Job Date** or after its **Due Date**. Published days do not change. See [Planning Rules](routewise-planning-rules.md), section 5.6.

Only the user who started the run sees its progress.

### 5.16 Keyboard Shortcuts

| Key | Action |
|---|---|
| Left arrow, Right arrow | Previous or next day |
| / | Search jobs |
| P | Plan the day (only before the first plan) |
| R | Re-plan (keeps locked jobs) |
| F | Full map |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |
| Shift + drag | Select jobs on the map |
| Esc | Clear focus and selection |
| ? | Show the shortcuts |

### 5.17 Search a Job

1. Type a job number or a customer name in **Search jobs or customers**.
2. Press Enter. The job card of the first match opens.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Not possible: (reason) | The change breaks a rule, such as a skill, a vehicle, a time window or the working day. Pick another technician or time. A manager can override. |
| Not possible: the technician already started or finished a job this would move | Started and finished jobs stay with their technician. No role can override this. |
| The plan was changed by someone else. Reload and try again. | Another person changed the plan. The screen reloads. Make the change again. |
| The plan is being calculated. Please wait. | A plan run is in progress. Wait for the end. |
| This plan is published. Use Re-plan to keep your changes. | A full plan is refused on a published plan. Click **Re-plan**. |
| Plan the day before you publish. | The plan has no routes. Plan the day first. |
| Published (n) routes. (n) technicians without a login cannot open the app (...) | Add a **User** to those technicians. See [Technicians](routewise-technicians.md). |
| Nothing changed since the last publish | No route changed. Nothing was sent. |
| **Live updates paused** | The socket.io connection is down. Changes of other users and technicians show after a reload. Ask the administrator to check socket.io. |
| A dashed line on the map | The road service gave no line for this leg. Use **Redraw roads** later. |
| The screen shows "Travel times are real. Route lines are straight (...)" | The road service is Google Maps with **Draw Google's route lines** off. This is normal. |
| The board could not be loaded | The server did not answer. Click **Retry**. |

See [Troubleshooting](routewise-troubleshooting.md) for more.

## 7. Important Notes

- Every plan has a revision number. An edit from an old screen is refused.
- Undo goes back up to 50 steps for each plan.
- Plan day, Re-plan and Plan several days never move or reset a job that is On the way, In progress, Done or Could not do.
- While a plan run is in progress, no edit and no publish is possible.
