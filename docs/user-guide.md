# RouteWise user guide

## Roles

| Role | What the person does |
|---|---|
| RouteWise Manager | Runs the setup. Changes settings. Can override a rule on the Dispatch screen. |
| RouteWise Dispatcher | Plans days, edits plans, and publishes them. |
| RouteWise Technician | Uses the phone app. Sees only their own published route. |

## Set up

Open `/routewise/setup`. The page has ten steps. Each step saves when you click **Next**, so you can stop and continue later.

1. **Welcome.** Pick the company, the country, and the units.
2. **Map and roads.** Pick a road service. Click **Test roads**. A green message and a route on the map mean it works.
3. **Depots.** Search an address. Click the map to move the pin. A depot is where technicians pick up parts.
4. **Working day.** Set the hours, the break, and the longest overtime. Pick a holiday list.
5. **Skills and job types.** Start from a template for your trade. Add skills as needed.
6. **Technicians.** Enter a name, an email, the skills, and where the day starts. RouteWise sends an invitation to the email.
7. **Extras.** Turn on the automatic plan for tomorrow, the stock check, or the HRMS leave reader.
8. **Planning style.** Pick a preset. The sliders are optional.
9. **Jobs.** Enter jobs one by one, or import a spreadsheet.
10. **Ready.** Read the health check. Fix the amber items if they matter to you.

## Create jobs

A job needs a customer, an address with a map pin, a date, and a duration. A job type fills in the duration and the skills.

### Create jobs from a Sales Order

1. Open a submitted Sales Order.
2. Click **RouteWise > Create Service Jobs** and confirm.

RouteWise makes one job for each item line:

| Job field | Taken from |
|---|---|
| Date | The delivery date of the line. If the line has none, the delivery date of the order. |
| Customer, company | The order. |
| Address | The shipping address. If there is none, the customer address. |
| Phone | The contact phone of the order. |
| Description | The item name, the quantity, and the order number. |
| Duration and skills | The default job type. Pick it on the setup page, step 9. |

A line is skipped when it has no delivery date, or when the order has no address. If you click the button again, RouteWise skips lines that already have a job.

If the address has no pin, RouteWise looks it up in the background. You can also open the address in Desk and click **RouteWise > Set map pin**.

Set a time window when the customer needs a visit at certain hours. RouteWise starts the job inside the window.

## Plan a day

1. Open **Dispatch** and pick the day.
2. Click **Plan day**. The progress bar shows each step.
3. Read the result:
   - The map shows one color per technician. Click a technician to see only their route.
   - The right panel lists the jobs that were not planned. Each card gives the reason.
   - A dashed line means the travel time is an estimate.

### Planning style

| Style | Use it when |
|---|---|
| Balanced | You have no strong preference. |
| Least driving | Fuel and drive time matter most. |
| Important jobs first | Urgent jobs must never be dropped. |
| Fair workload | Everyone must finish at about the same time. |

Change the style, then click **Re-plan**.

### Compare plans

Not sure which style to use? Open the **...** menu and click **Compare plans**. RouteWise plans the same day once in each style. It takes about as long as one plan. Each card shows the result:

- jobs planned and not planned;
- driving and overtime, with the change against your current plan (green = better, red = worse);
- the gap between the busiest and the least busy technician.

Styles that give the same routes share one card. Click **Use this plan** to apply one. You can undo it like any other change. Nothing changes until you click. If someone changes the plan in the meantime, the cards are refused. Compare again.

### Plan several days together

Use this when one day has more work than it can hold. In the **...** menu click **Plan the next 3 days together** or **Plan the next 7 days together**. The days start at the day you are viewing.

- RouteWise makes a plan for each day that has technicians, and plans all of them in one run.
- A job that does not fit today moves to the next day that has room. It never moves past its **Due date**, and never before its **Job date**.
- Urgent jobs stay on the first day when there is room. Low-priority jobs move first.
- A job that moved keeps its place on the later day. **Plan day** or **Re-plan** on the first day does not pull it back.
- A published day is not changed. Jobs on it stay where they are.
- Locked jobs keep their technician and their day.
- A job with no room before its due date is listed as **No room before the due date**.
- Each technician starts and ends every day at the usual place. There are no overnight stays.
- Rush hours use the settings of the first day.

## Change a plan

Every change checks the rules and shows the effect. A moved job becomes **locked**. A locked job stays with its technician when you click **Re-plan**.

| Action | How |
|---|---|
| Move a job | Drag it to another technician in the list, on the timeline, or onto a route on the map. |
| Reorder | Drag it inside a technician list. |
| Move many jobs | Hold Shift and drag a box on the map. Then drag one of the selected jobs. |
| Put a job in the best place | Click **Put it there** on a card in the Not planned panel. |
| Remove a job | Drag it to the Not planned panel, or use **Remove** on the job card. |
| Undo or redo | Press Ctrl+Z or Ctrl+Shift+Z. |

If a move breaks a rule, RouteWise shows why and does not make the change. A RouteWise Manager can click **Do it anyway**. RouteWise logs the override on the plan.

Click **Where is everyone?** on the map to move through the day. A dot shows where each technician is at that time.

### Buttons

| Button | What it does |
|---|---|
| Plan day | Plans every job from the beginning. |
| Re-plan | Plans again. Locked jobs keep their technician and order. |
| Fill gaps | Adds jobs that are not planned to the current routes. It changes nothing else. Find it in the **...** menu. |
| Compare plans | Plans the day in every style and shows the results side by side. Find it in the **...** menu. |
| Plan 3 or 7 days together | Plans several days in one run and moves jobs that do not fit to a later day. Find it in the **...** menu. |
| Plan other days | Plans every other day in the day strip that has jobs but no plan. Find it in the **...** menu. |
| Unlock all | Removes every lock. Find it in the **...** menu. |
| Publish | Shows the routes to technicians and emails them. |

After you publish, a change marks the route as changed. Click **Re-publish** to tell the technician.

### The day strip

The strip above the map shows 28 days. Each day shows its jobs, how full the technicians' hours are, and the state of its plan: gray = no plan yet, blue = planned, green = published. A day that is a holiday for the depot shows **Day off**.

### On a phone or tablet

On a narrow screen, Dispatch shows one pane at a time. Use the tabs under the toolbar: **Map**, **Technicians**, **Not planned**, and **Timeline**.

## Technician app

Open `/routewise/tech` on the phone and sign in. Add the page to the home screen.

1. Read the **Next stop** card.
2. Tap **Navigate** to open the phone map app.
3. Tap **On my way**, then **I have arrived**.
4. Open **Details** to finish the job or to report that it could not be done.

If the phone has no signal, the app keeps your status changes and sends them later.

## Keyboard shortcuts

| Key | Action |
|---|---|
| Left, Right | Previous or next day |
| / | Search jobs |
| P | Plan the day |
| R | Re-plan |
| F | Full map |
| Ctrl+Z, Ctrl+Shift+Z | Undo, redo |
| Esc | Clear focus and selection |
| ? | Show all shortcuts |

## Why a job is not planned

| Reason | What to do |
|---|---|
| No map pin | Set the pin on the address. |
| No technician has the skill | Add the skill to a technician, or change the job. |
| No matching vehicle | Give a technician the vehicle type. |
| No road to this job | Check the pin. It may be in the water or off the road network. |
| Outside working hours | Change the time window or the hours. |
| No room before the due date | Every day up to the due date is full. Add overtime, move a job, or change the due date. |
| Nobody works on its days | Nobody works on the days this job can be done. Change the dates or the technicians' days off. |
| Does not fit | The working day is full. Add overtime, move a job, or use another day. |
| Fits, but costs extra driving | Click **Put it there** if you accept the extra driving. |

## Traffic

Road services give free-flow times. RouteWise can slow drives down at rush hour, so a plan is not too hopeful.

Open **RouteWise Settings > Traffic** and pick a mode:

- **Off.** Drives take free-flow time.
- **Manual.** Enter the time periods and a slow-down for each. A time with no row is planned at free flow. A slow-down of 1.3 means the drive takes 30 % longer. Press **Traffic > Use typical rush hours** for a start.
- **Google typical traffic.** The same as HERE, with your Google key. See Google Maps in the self-hosting guide.
- **HERE typical traffic.** Press **Traffic > Update from HERE**. RouteWise cuts the working day into steps (**Time step**, 60 minutes by default) and asks HERE how much slower a drive is in each step, based on past traffic. Every time of the day gets a slow-down, with no gaps. The table is replaced by the answer, and neighbouring steps with the same slow-down are joined. It repeats this on the 1st of each month at 03:00.

Things to know:

- This is typical traffic, not live traffic. It cannot know about today's accident.
- You need a free HERE API key (platform.here.com) with Matrix Routing on. One update uses about 350 transactions with a 60-minute step (about 190 with 120 minutes). Check the limits of your HERE plan.
- The factors apply to every depot and day. **Weekdays only** is on by default.
- Dispatch shows a **Traffic** label, and the timeline shows the rush hours as hatched bands.
- The planner uses the average slow-down of the working day. It then checks every route with the real time of day, and takes out a job that no longer fits.
- Keep some spare time in the day as well. A day filled to 90 % copes with surprises better than a day filled to 100 %.

## Settings that RouteWise works out for you

You do not need to tune these. Each one has a sensible automatic value:

| Setting | How it is set |
|---|---|
| Matrix block size | 0 = automatic. It uses the limit of your road service. Set it only if you raised the limit on your own Valhalla or OSRM server. |
| Solver time limit | 0 = automatic. A day with more jobs and technicians gets more time (10 to 120 seconds). |
| Estimate speed and detour factor | Used only when roads are not available. RouteWise learns them from the road times your road service already gave, and refreshes them every week. You can type your own values when you pick "Estimates only". |
| Traffic slow-downs (HERE) | Fetched for the whole working day. See Traffic above. |
| Road data version | Changes when you press **Roads > Clear saved road times** in RouteWise Settings. |

The map can be OpenFreeMap (free, no limits) or Google Maps (a small free amount, then paid). See Google map tiles in the self-hosting guide.

Fields that only matter for one choice are hidden until you pick it. For example, the server URL shows only for Valhalla and OSRM, and the HERE key only for HERE traffic.

The setup page shows what is already set up. Each step in the list on the left has a one-line summary, such as "OpenRouteService · working" or "20 technicians". A step with an amber mark needs attention, for example when the road service refuses the key. RouteWise saves the result of the last road check, so you can see it without testing again.
