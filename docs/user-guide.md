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
| Fill gaps | Adds jobs that are not planned to the current routes. It changes nothing else. |
| Unlock all | Removes every lock. |
| Publish | Shows the routes to technicians and emails them. |

After you publish, a change marks the route as changed. Click **Re-publish** to tell the technician.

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
| Does not fit | The working day is full. Add overtime, move a job, or use another day. |
| Fits, but costs extra driving | Click **Put it there** if you accept the extra driving. |
