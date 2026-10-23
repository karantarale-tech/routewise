# Not planned reasons

Each job that has no route shows one reason. RouteWise checks the reasons in this order, so the first reason that applies is the one shown.

| Code | Shown as | Why | What to do |
|---|---|---|---|
| NO_PIN | No map pin | The address has no latitude and longitude. | Set the pin on the address. |
| NOBODY_WORKING | Nobody works on its days | (Plan several days) Nobody works on any day the job may use. | Change the dates, or the days off. |
| NO_SKILL | No technician has the skill | No technician has every skill of the job. | Add the skill to a technician, or change the job. |
| NO_VEHICLE | No matching vehicle | Technicians with the skills do not have the vehicle type. | Give a technician the vehicle type. |
| NO_ROAD | No road to this job | The road service finds no road to the pin. | Check the pin. It may be in water or off the road network. |
| OUTSIDE_HOURS | Outside working hours | The time window is outside every technician's hours. | Change the window or the hours. |
| DOES_NOT_FIT | Does not fit | The job alone does not fit in a working day, or the days are full. | Add overtime, move a job, or use another day. |
| DOES_NOT_FIT_HORIZON | No room before the due date | (Plan several days) Every day up to the due date is full. | Add overtime, move a job, or change the due date. |
| NOT_WORTH_IT | Fits, but costs extra driving | The job fits, but the planner left it out because of the extra driving. | Click **Put it there** if you accept the extra driving. |
| UNASSIGNED | Removed from the plan | A dispatcher removed it. | Drag it back onto a route. |
| NEW | Not planned yet | The job was added after the last plan run. | Click **Re-plan** or **Fill gaps**. |

## Hints

After a plan run, RouteWise tries each dropped job in every position of every allowed route.

- When the job fits somewhere, its reason becomes NOT_WORTH_IT. The card shows the hint, for example "Fits with Anna but adds 22 min driving". **Put it there** puts the job in that place.
- When it fits nowhere, the reason stays DOES_NOT_FIT. The card says what blocks it, for example "No room: the working day is full, the time window cannot be met".
