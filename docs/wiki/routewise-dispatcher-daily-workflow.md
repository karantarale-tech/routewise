# Dispatcher Daily Workflow

## 1. Purpose

To define the daily tasks of a dispatcher, from the jobs of tomorrow to the review of the day.

## 2. Scope

A RouteWise Dispatcher does these tasks each working day. A RouteWise Manager can do them too.

## 3. Before You Start

- The guided setup is complete.
- You know the Dispatch screen. See [Dispatch](routewise-dispatch.md).

## 4. Open the Page

- Open `/routewise/dispatch`.
- Keep Desk open in a second tab for jobs, technicians and time off.

## 5. Procedure

### 5.1 Before the Day

Do these steps on the day before, in the afternoon.

1. Make sure that the new jobs exist. Make them from Sales Orders or by hand. See [Jobs](routewise-jobs.md).
2. In Desk, add Unavailability records for the time off of tomorrow. See [Technicians](routewise-technicians.md).
3. Open **Dispatch** and click tomorrow in the day strip.
4. Read the bar of tomorrow. If it is red, the day has more job hours than technician hours.
5. If the day is too full, click **...** > **Plan the next 3 days together**.

If **Plan tomorrow automatically** is on, RouteWise makes the plan in the evening. Check it the next morning. See [Automation](routewise-automation.md).

### 5.2 Plan

1. Open tomorrow.
2. If the day has no plan yet, click **Plan day**.
3. If the day has a plan, click **Re-plan**.
4. Wait for the message "Planned (n) of (n) jobs".

### 5.3 Review

1. Read the **Not planned** panel.
2. If a card shows **No map pin**, click **Fix address** and set the pin. Then click **Re-plan**.
3. If a card shows **Put it there**, decide if the extra driving is acceptable. Click **Put it there** to accept.
4. Read the figures bar. Check **Overtime** and **Busy**.
5. If the plan shows **Estimated times**, click **...** > **Redraw roads (travel times were estimated)** when the road service is back.
6. Drag jobs to correct the routes. Lock the jobs that must not move.
7. If you are not sure about the style, click **...** > **Compare plans (try every style)**. Click **Use this plan** on the best card.

### 5.4 Publish

1. Click **Publish**.
2. Read the message.
3. If the message names technicians without a login, add a login to those technicians.

The technicians get an email and see the route in the app. If customer updates are on, the customers get the arrival window.

### 5.5 During the Day

1. Keep the Dispatch screen open on today.
2. Watch the stop status in the technician list. The screen updates when a technician taps a button.
3. Watch the dots on the map. They show where the technicians are while the app is open.
4. If a technician reports **Running late**, the stop shows the minutes late.
5. If a job must move, drag it and click **Re-publish**.
6. If a customer calls, open the job card and click **Tracking link**. Send the link to the customer.
7. If an update from a technician is refused, the technician sees it in the app. Ask the technician for the details and correct the job in Desk.

### 5.6 After the Day

1. Open the jobs with the status Could not do. Read the **Technician notes**.
2. Make a new job for each visit that must happen again.
3. Open **Insights** and read the jobs done and the arrivals on time. See [Insights](routewise-insights.md).

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| **Plan day** is off | The day has no jobs. Add a job for the day first. |
| The plan stays in Planning | A worker stopped. Click **Cancel**, then plan again. |
| A technician does not see the route | The route is not published, or the technician has no login. Publish, or add a login. |
| The screen shows **Live updates paused** | Reload the page. If it stays, tell the administrator. |

See [Troubleshooting](routewise-troubleshooting.md).

## 7. Important Notes

- Publish only after you check the plan. A published change sends new messages to customers whose time changed.
- Started and finished jobs stay with their technician. Re-plan does not move them.
- Lock a job before Re-plan if it must keep its technician and order.
