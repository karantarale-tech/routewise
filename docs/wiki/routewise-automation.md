# Automation

## 1. Purpose

To define how RouteWise plans and publishes tomorrow by itself, and which scheduled jobs it runs.

## 2. Scope

A RouteWise Manager turns the automatic plan on. A system administrator makes sure that the scheduler runs.

## 3. Before You Start

- The scheduler of the site is on. Run `bench --site <site> enable-scheduler`.
- A worker runs the `long` queue.
- The guided setup is complete. The automatic plan and the automatic pin lookup do nothing before **Plan your first day** on the last setup step.

## 4. Open the Page

- Guided setup, step **Extras**.
- RouteWise Settings, tab **Automation**. See [RouteWise Settings](routewise-settings.md).

## 5. Procedure

### 5.1 Turn the Automatic Plan On

1. Open RouteWise Settings, tab **Automation**.
2. Select **Plan tomorrow automatically**.
3. Set **Plan at**. The default is 19:00.
4. Optional: select **Publish it too**. Leave it off if a dispatcher must check the plan first.
5. Click **Save**.

### 5.2 Know What the Automatic Plan Does

Every 15 minutes, RouteWise checks the time. After **Plan at**, it does these steps for each depot:

1. It skips the depot when tomorrow is a holiday. It uses the depot holiday list, else the default holiday list.
2. It skips a day that already has a plan in any status other than Draft or Failed, or a plan with routes.
3. It skips a Failed plan that it tried less than one hour ago.
4. It makes the plan for tomorrow, if there is none.
5. It starts the plan run as a background job. Each depot is a separate job.
6. If **Publish it too** is on, it publishes the plan after a successful run only.

When one depot fails, the other depots still get their plan. RouteWise logs the error in the Error Log.

Opening a day on the Dispatch screen makes an empty Draft plan. The automatic plan still plans that day.

### 5.3 Know the Scheduled Jobs

| When | Job | What it does |
|---|---|---|
| Every 10 minutes | Find missing pins | Looks up the map pins of open jobs that have none, 20 addresses at a time. It stops early when no search service answers. Needs a complete setup. |
| Every 15 minutes | Plan tomorrow | First frees plans that are stuck in Planning because a worker stopped. Then it runs the automatic plan of section 5.2, when it is on. |
| 03:00 on the 1st of each month | Update typical traffic | Asks HERE or Google for typical traffic again, when **Traffic** is HERE or Google typical traffic and a key is saved. |

The times are in the time zone of the site.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| No plan was made for tomorrow | The scheduler is off, the setup is not complete, **Plan tomorrow automatically** is off, the time is before **Plan at**, tomorrow is a holiday, or the day already has a plan. Check each item. |
| The plan was made but not published | **Publish it too** is off, or the run failed. Open the day on the Dispatch screen and read the error. |
| "RouteWise auto-plan for (depot) failed" in the Error Log | Read the error. Correct the cause. RouteWise tries a Failed plan again after one hour. |
| Pins are not found | The scheduler is off, the setup is not complete, or no search service answers. |

## 7. Important Notes

- The automatic plan uses the planning style in RouteWise Settings.
- The automatic plan does a full plan of the day. It does not change a day that a dispatcher already planned or published.
- Check the automatic plan each morning before the technicians start.
