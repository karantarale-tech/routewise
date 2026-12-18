# Edits and undo

Every dispatcher change goes through `routewise/planning/edit.py`. The endpoints in `api/edit.py` are thin: they check write permission, clean the ids, call `edit`, and announce the result.

## Revisions and locking

`_open(plan_name, revision)`:

1. Reads the plan row with `for_update=True`. Two edits at the same time run one after the other.
2. Refuses when the plan status is Planning.
3. Refuses when `revision` is not the plan's current revision.
4. Returns a `PlanState`: the collected problem, road matrices, checks, and the current order per technician.

`save_solution` raises `revision` by one on each save.

## The Editor

```python
editor = Editor(state)
editor.remove(job_id, to_not_planned=False)
editor.place(job_id, tech_id, position)     # -1 = best place
editor.commit(summary, force, locked=(), target=None, unlock=(), only_stops=False)
```

`commit`:

1. Sets `locked_to` on the moved jobs.
2. Times every route with `time_route`.
3. Collects blocking violations with `rules.check_route`.
4. Returns `{ok: False, blocked}` with the code `ALREADY_STARTED` when the edit moves a started or finished job to another technician (`started_and_moved`). `force` does not change this. Undo and redo make the same check.
5. Returns `{ok: False, blocked}` unless `force` and the user is a System Manager or RouteWise Manager. An override adds a comment to the plan.
6. Writes `locked` on the jobs.
7. Finds the touched technicians: changed order, or holding a job whose lock changed.
8. Calls `save_solution(..., "Edit", only=touched, summary=summary)`.
9. Calls `shapes.draw_routes(plan, only=touched)`.
10. Returns `{ok, revision, delta_drive_min, changed}`.

## Operations

| Function | What it does |
|---|---|
| `move_jobs(plan, revision, jobs, to_technician, position, force)` | Removes the jobs, places them, locks them to the target |
| `remove_jobs(plan, revision, jobs)` | Moves the jobs to Not planned as `UNASSIGNED` and unlocks them |
| `set_locked(plan, revision, jobs, locked)` | Changes the lock only |
| `best_position(plan, job, technician)` | Preview for a drag. Saves nothing. |
| `apply_orders(plan, revision, orders, not_planned, summary)` | Replaces all orders (Compare plans) |
| `undo(plan, revision)`, `redo(plan, revision)` | Moves along the snapshots |

## Snapshots

Each plan run and each edit saves a Route Plan Snapshot through `save.create_snapshot`. The snapshot holds every route as `[[job, locked], …]` and the not-planned reasons.

`Route Plan.snapshot_cursor` points to the snapshot on screen.

- `_step(direction)` finds the snapshot before or after the cursor, ordered by `creation`.
- `_restore` sets the orders and locks from the snapshot, times every route, saves without a new snapshot, draws, and moves the cursor.
- `_move_cursor` deletes the snapshots after the cursor when a new snapshot is saved. So a new edit after an undo drops the redo steps.

## Realtime

`api/edit._announce` publishes `routewise_plan_updated` `{plan, revision, by}` to the plan's document room after commit. Other open boards reload when the revision differs and the change came from another user.
