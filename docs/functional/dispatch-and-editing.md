# Dispatch and editing

The Dispatch screen is at `/routewise/dispatch`. It shows one Route Plan at a time.

## Parts of the screen

| Part | What it shows |
|---|---|
| Toolbar | Day and depot, planning style, search, undo and redo, the plan buttons, and the **...** menu. |
| Day strip | 28 days. Each day shows its jobs, how full the hours are, and the plan state: gray = no plan, blue = planned, green = published. A holiday shows **Day off**. |
| Figures bar | Planned jobs, driving, overtime, how busy the day is, and the road source. During a run it shows the progress bar. |
| Technician list | One list per technician, with the stops in order. |
| Map | One color per technician. Routes follow the roads. A dashed line is an estimate. |
| Not planned panel | Each job that has no route, grouped by reason. |
| Timeline | One row per technician. It shows working hours, overtime, and rush hours. |

On a narrow screen, the panes become tabs: Map, Technicians, Not planned, Timeline.

## Edits

| Edit | How |
|---|---|
| Move a job | Drag it to another technician in the list, on the timeline, or onto a route on the map. |
| Reorder | Drag it inside a technician list. |
| Move many jobs | Hold Shift and drag a box on the map. Then drag one of the selected jobs. |
| Best place | Click **Put it there** on a Not planned card. |
| Remove a job | Drag it to the Not planned panel, or click **Remove** on the job card. |
| Lock or unlock | Use the lock on the job card. **... > Unlock all jobs** removes every lock. |
| Undo, redo | Ctrl+Z, Ctrl+Shift+Z, or the toolbar buttons. |

While you drag a job, RouteWise shows where it fits best on the target route.

## What happens on every edit

1. RouteWise times the changed routes again.
2. It checks every hard rule.
3. If a rule breaks, it refuses the edit and says why. A Manager can click **Do it anyway**.
4. A job that the technician started or finished stays with that technician. No edit, undo or compared plan can move it to another technician, and a Manager cannot override this.
4. It saves the routes.
5. It locks each moved job to its new technician.
6. It saves an undo step.
7. It fetches road lines for the changed legs only.
8. It tells every other open Dispatch screen to reload.

A toast shows the change in driving, for example "Moved 1 job to Anna (+12 min driving)".

## Two dispatchers at once

Every plan has a revision number. Each edit raises it by one.

- An edit sent with an old revision is refused: "The plan was changed by someone else. Reload and try again."
- Two edits at the same moment run one after the other.
- No edit is possible while a plan run is in progress.

## Undo and redo

Every plan run and every edit saves a snapshot of the routes. Undo goes back one snapshot. Redo goes forward. A new edit after an undo drops the redo steps.

## Time scrubber

Click **Where is everyone?** on the map. Move the slider through the day. A dot shows where each technician is at that time: driving, at a job, or waiting.

## Keyboard shortcuts

| Key | Action |
|---|---|
| Left, Right | Previous or next day |
| / | Search jobs |
| P | Plan the day |
| R | Re-plan |
| F | Full map |
| Ctrl+Z, Ctrl+Shift+Z | Undo, redo |
| Shift + drag | Select jobs on the map |
| Esc | Clear focus and selection |
| ? | Show all shortcuts |
