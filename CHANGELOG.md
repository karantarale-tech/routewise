# Changelog

## Unreleased

### Fixed

- OpenRouteService works again. HeiGIT closed `api.openrouteservice.org` on 2026-11-24, and RouteWise now calls `api.heigit.org/openrouteservice` for roads and `api.heigit.org/pelias/v1` for address search. A site that saved the old address uses the new one. Existing API keys keep working.
- A stop status only moves forward: On the way, Arrived, then Done or Could not do. A repeated or backward tap is ignored. The customer gets each message one time only.
- **Done** without a note keeps the existing notes of the job.
- The technician app never drops queued updates without a message. When the session expires, the app keeps the queue, opens the login page, and sends the queue after login.
- The technician app lists refused updates in a red banner with **Show**, **Hide** and **Dismiss**.
- Queued updates follow their job, so they still apply after a dispatcher edits the route.
- **Running late** is queued and sent later when the phone has no signal.
- A reload of a stop page in the technician app works.
- Plan day, Re-plan and Plan week never move or reset a job that is On the way, In progress, Done or Could not do.
- A job with no depot is never put on the routes of two depots.
- A plan stuck in Planning after a worker stopped recovers. **Cancel** resets it, and a plan whose run is gone counts as failed.
- A failed re-plan of a published plan keeps the plan Published.
- Plan week locks its days and skips a day that someone edited or published during the run.
- The automatic plan also plans a day that has only a Draft or a Failed plan. It runs each depot as a separate background job and publishes only after a successful plan.
- A cancelled job on a route no longer breaks edits.
- Deleting a plan keeps the technician on started and finished jobs.
- When no address search service answers, the address stays **Not set** and the scheduled lookup tries again. It is no longer marked **Not found**.
- **Test roads** on the setup page tries one time, so it answers inside one web request.
- Live updates use the same address as the page on a production site, on any port.

### Changed

- RouteWise sends customer text messages itself through the SMS Settings gateway. Dispatchers and technicians do not need the SMS role.
- The tracking link (**Tracking link** on the job card) is saved and stays the same link.
- Search-as-you-type on the setup page does not use the public Nominatim server.
- **Server URL** is for OpenRouteService, Valhalla and OSRM only. A change of road engine clears an old server URL.
- **Matrix block size** can raise the block for Valhalla and OSRM, but can only lower it for Google.
- A `bench migrate` no longer gives back ERPNext rights that an administrator removed. The install gives them one time.
- Uninstall removes the RouteWise roles from the ERPNext doctypes and removes an unchanged custom permission copy.
- The progress of a Plan week run goes only to the user who started it.
- The Desk sidebar is a module Sidebar.
- The technician app has a **Sign out** button.
- The Dispatch screen shows **Live updates paused** when it loses the live connection, and a **Retry** button when the board cannot load.
- New database indexes for Service Job, Technician Route and Technician Route Stop.
- Requirements: Frappe 16 and ERPNext 16, Python 3.14.
- License: AGPL-3.0.
- New user documentation in `docs/wiki`, for Frappe Wiki Git Sync.

### Security

- RouteWise sends the Google key only to Google's own address.
- The map settings and the Google tile count are only for RouteWise staff and technicians, not for portal users.
- On a shared phone, the cached route and the queue of one user are never shown to or sent as another user.
- **Sign out** removes the route copy and the offline pages from the phone.

## 0.0.1

- First version.
