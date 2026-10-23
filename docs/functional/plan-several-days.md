# Plan several days

Plan several days solves a busy period in one run. A job that does not fit on the first day moves to a later day that has room.

## How to use it

1. Open the Dispatch screen on the first day of the period.
2. Click **... > Plan the next 3 days together** or **... > Plan the next 7 days together**.
3. Wait for the run. The progress bar shows each step.
4. Open each day to check it. Publish each day when it is ready.

The period starts at the day on the screen and counts calendar days, weekends included.

## What it does

- It makes a Route Plan for each day of the period that has at least one working technician. Days with nobody working get no plan.
- It plans all those days in one run. Each technician on each day is one route.
- It saves one Route Plan per day.

## Which day a job goes on

| Rule | Detail |
|---|---|
| Not before the job date | A job never goes on a day before its job date. |
| Not after the due date | A job with a due date never goes on a later day. |
| No due date | The job may go on any day up to the end of the period. |
| Overdue job | A job already past its due date may go on the first day with working technicians. |
| Waiting has a cost | Each day of delay costs about four hours of driving, times the priority factor. An Urgent job costs 50 times more to delay than a Low job. So urgent jobs stay on the first day, and low-priority jobs move first. |
| Locks | A locked job stays with its technician on its day. |
| Started jobs | A job that is On the way or In progress stays on its day. |

## Days that are left alone

- A **published** day is not changed. Its jobs stay where they are, and no other day takes them.

## After the run

- A job that moved to a later day keeps its place there. When you later plan the first day again with **Plan day** or **Re-plan**, the moved job is not pulled back.
- A job that fits on no day before its due date is in the Not planned panel of its first possible day. Its reason is **No room before the due date**.
- A job whose possible days have nobody working gets the reason **Nobody works on its days**.

## Limits

- Each technician starts and ends every day at the usual place. There are no overnight stays.
- The rush hours of the first day apply to the whole period.
- The planner gets the normal automatic time limit (up to 120 seconds) for the whole period.
- A run cannot be cancelled from the screen.
- The Not planned panel of a day shows a hint (Put it there) only for a route on that same day.
