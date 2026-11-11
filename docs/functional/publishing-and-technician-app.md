# Publishing and the technician app

## Publish

A planned route is visible to dispatchers only. **Publish** makes the routes visible to the technicians.

When a dispatcher clicks **Publish**:

1. Each route that is new or changed becomes **Published**.
2. Each job on those routes becomes **Scheduled**.
3. Each technician with a login gets an email: "Your route for Monday 03 March". The email has the number of jobs, the drive time, a link to the app, and the route sheet as a PDF when PDF printing works.
4. Each technician's open app shows a banner that the route changed.

A plan can be published only after it is planned.

A technician without a login cannot open the app. Publish says how many routes belong to such technicians. To give a technician a login, set **User** on the Technician.

## Changes after publishing

An edit to a published route marks it **changed after publish**. The technician sees the old route until the dispatcher clicks **Re-publish**. Re-publish sends only the changed routes, with the subject "Your route for … was updated".

## Route sheet

The print format **Technician Route Sheet** prints one route with its stops and times. Use it from the Technician Route form, or from the email attachment.

## The technician app

The technician opens `/routewise/tech` on the phone and signs in. The page can be added to the home screen and works like an app.

| Screen | What it shows |
|---|---|
| Today | The route on a map, and the **Next stop** card. Without a route today, the next published route. |
| Stop | The job details: customer, address, phone, window, description. The status buttons, **Add photo** and **Signature**. |
| Directions | Turn-by-turn steps from the road service, and a **Navigate** button that opens the phone's map app. |

### Reporting progress

| Button | Stop status | Job status |
|---|---|---|
| On my way | On the way | On the way |
| I have arrived | Arrived | In progress. The arrival time is saved as the actual start. |
| Done | Done | Done. The time is saved as the actual end, with the note. |
| Could not do | Could not do | Could not do, with the note. |
| Running late | | The stop shows the minutes late on the Dispatch screen. |

The Dispatch screen updates within seconds of each change.

The first time a technician opens a new or changed route, RouteWise records that they saw it.

### No signal

The app keeps working without a signal. It stores each status change, photo and signature on the phone and sends it when the signal comes back. Sending the same change twice is safe.

Offline use needs HTTPS. Browsers do not run the offline part of the app on plain HTTP.

## Started and finished jobs

A job that is On the way or In progress stays with its technician when the day is planned again. A job that is Done or Could not do is never planned again. The progress a technician recorded on a stop is kept when the route is saved again.
