# Troubleshooting

## 1. Purpose

To define the cause and the fix of each RouteWise message and of the common problems.

## 2. Scope

Managers, dispatchers and system administrators use this page when RouteWise shows a message or does not work as expected.

## 3. Before You Start

- Note the exact message.
- Note the screen and the action that showed it.
- For a background error, open the Error Log in Desk. RouteWise errors have titles that start with "RouteWise".

## 4. Open the Page

Find the message in the tables below. The tables follow the area of RouteWise.

## 5. Procedure

### 5.1 Common Problems

| Problem | Cause and fix |
|---|---|
| A plan stays at the progress bar, or a day stays in Planning | No worker runs the `long` queue, or a worker stopped during the run. Start the workers. Click **Cancel**. RouteWise also frees a stuck plan every 15 minutes and when you plan or publish the day again. |
| **Live updates paused** on the Dispatch map | The socket.io connection is down. Make sure that the socket.io process runs and that nginx sends `/socket.io` to it. Reload the page. |
| The technician app does not work offline, or does not install | The site uses HTTP. Browsers allow the offline part of an app on HTTPS only. Set up HTTPS. |
| No pins are found, and the automatic plan does not run | The scheduler is off. Run `bench --site <site> enable-scheduler`. Also make sure the guided setup is complete. |
| Pins stay **Not set** | No address search service answers. RouteWise tries again every 10 minutes. Set your own search server, or place the pins by hand. |
| Valhalla does not start, or the test reaches another program | Port 8002 is in use by a second Frappe bench. Map Valhalla to another port, for example `-p 127.0.0.1:8902:8002`. |
| Customers or technicians get no email | The site has no default outgoing Email Account. Add one. |
| The plan shows **Estimated times** | The road service did not answer for some pairs. Click **...** > **Redraw roads** when the service is back. |

### 5.2 Setup and Settings

| Message | Cause and fix |
|---|---|
| Only a RouteWise Manager can change the setup. | The user is not a RouteWise Manager or a System Manager. Give the user the role. |
| Address search is not available. The address search service did not answer. Try again, or enter the pin on the map. | No search service answered. Try again later, or click the map. |
| There is no starter template named (name). | Select a template from the list. |
| Pick a road service to test. | Select a road service before **Test roads**. |
| Enter the Valhalla URL. / Enter the OSRM URL. | Type the server address in **Server URL**. |
| Enter the Google API key. | Type the key in **Google API key**. |
| Enter the Valhalla URL in RouteWise Settings / Enter the OSRM URL in RouteWise Settings / Enter the Google API key in RouteWise Settings | The saved settings miss the address or the key. Complete them. |
| Add an OpenRouteService API key | Type the key in **OpenRouteService API key**. |
| The Google key for the map must be a different key from the Google API key. (...) | Google key reuse is refused. Make a separate map key, limited to the Map Tiles API and your website address. |
| The Google map key is the same as the server key, so it was not used. (...) | An older setting has the same key. Type a separate map key. |
| Only RouteWise users can use the map. | The user has no RouteWise role. |
| Pick Off, Manual, HERE typical traffic or Google typical traffic. | Select a traffic mode from the list. |
| Incomplete traffic period: Each traffic period needs a start time, an end time and a factor. | Complete each row of the slow-down table. |
| Pick HERE or Google typical traffic first. | **Update from** works for HERE or Google mode only. |

### 5.3 Road and Traffic Services

| Message | Cause and fix |
|---|---|
| OpenRouteService refused the API key (...). The key may be wrong, switched off or over its limit. (...) | HTTP 401 or 403. Check the key on openrouteservice.org. |
| OpenRouteService daily limit reached. Try again tomorrow or use your own Valhalla or OSRM server. | The daily limit of the free plan is used. RouteWise stops asking at once and uses estimates. Click **Redraw roads** the next day. |
| OpenRouteService unreachable: (...) / OpenRouteService error (code): (...) | The service did not answer, or answered with an error. Try again later. |
| Google refused the request (...). Check the API key, that the Routes API is switched on for it, and that billing is on for the Google Cloud project. | Correct the key or the Google Cloud project. |
| Google quota reached: (...) / Google daily quota reached: (...) | The quota of the key is used. Wait, or raise the quota in Google Cloud. |
| The monthly Google limit of (n) elements is used up (...). | **Monthly limit (matrix elements)** is reached. Raise it, or wait for the next month. |
| Google found no road between these places. | A pin is off the road network. Check the pins. |
| Google unreachable / Google error (code): (...) | Google did not answer. Try again later. |
| Valhalla unreachable: (...) / Valhalla error (code) | The server does not run, or **Server URL** is wrong. |
| OSRM unreachable: (...) / OSRM error (code): (...) | The server does not run, or **Server URL** is wrong. |
| OSRM refused the request as too big. Raise --max-table-size or lower the matrix size. | Raise `--max-table-size`, or lower **Matrix block size**. |
| Enter the HERE API key. | Type the key in **HERE API key**. |
| HERE refused the API key. Check the key and that Matrix Routing is on for it. | Correct the key on platform.here.com. |
| HERE limit reached. Try again later, or check your plan on platform.here.com. | The HERE plan is over its limit. Wait, or change the plan. |
| HERE found no roads between the sample locations. | The sample places are off the road network. Check the depot pins. |
| Add at least two depots or jobs with a map pin before asking HERE. / (...) before asking Google. | Typical traffic needs at least two pinned places. Add them. |

### 5.4 Jobs, Technicians and Pins

| Message | Cause and fix |
|---|---|
| Set both window times, or neither. | Set **Window From** and **Window To**, or clear both. |
| The time window must end after it starts. | Correct the window. |
| Duration must be more than zero. | Set **Duration (min)** to 1 or more. |
| Submit the Sales Order first. | Submit the Sales Order, then click **Create Service Jobs**. |
| Work start must be before work end. | Correct the hours of the technician. |
| The break window must end after it starts. | Correct **Break starts after** and **Break starts before**. |
| The end must be after the start. | Correct **From** and **To** on the Unavailability. |
| Pins can be set on Address, Depot and Technician only. | Open the pin page from one of these forms, or from a Service Job. |
| That is not a valid position. | Place the pin again. |

### 5.5 Planning and Dispatch

| Message | Cause and fix |
|---|---|
| This plan is published. Use Re-plan to keep your changes. | A full plan is refused on a published plan. Click **Re-plan**. |
| The plan is already being calculated. | A run is in progress. Wait for the end. |
| The plan is still being calculated. Try again in a moment. | Publish waits for the run. Try again later. |
| Plan the day before you publish. | The plan has no routes. Click **Plan day**. |
| There is already a plan for (date) at (depot): (plan) | One plan exists for each day and depot. Open the existing plan. |
| The plan is being calculated. Please wait. | An edit during a run is refused. Wait for the end. |
| The plan was changed by someone else. Reload and try again. | The screen was out of date. It reloads. Make the change again. |
| Job (job) can no longer be planned. Reload the plan. | The job was cancelled or finished. Reload the page. |
| These plans have expired. Compare again. | The Compare plans results are older than one hour. Compare again. |
| The plan was changed by someone else. Compare again. | The plan changed after the comparison. Compare again. |
| Not possible: (reason) | The change breaks a hard rule. Pick another place. A manager can click **Do it anyway**. |
| Nobody works on these days. | Plan several days found no working technician. Check holidays, time off and **Active**. |
| Planning was cancelled. | **Last Error** after **Cancel**. Plan the day again. |
| The planning run stopped before it finished. Please plan again. | A worker stopped during the run. Plan the day again. |
| Invalid weight: The weight (name) must be a number, not (value). | A slider value is not a number. Set it again. |
| Depot not found. | The depot does not exist. Select another depot. |
| Pick a range of 92 days or less. | Pick a shorter range on the Insights page. |

### 5.6 Technician App

| Message | Cause and fix |
|---|---|
| You are not set up as a technician. | The login is not linked to an active Technician. Set **User** on the Technician. |
| This is not your route. | The route belongs to another user, or is not published. |
| This job is no longer on your route. | The dispatcher moved the job. The update goes to the refused list. |
| Unknown stop. / Unknown stop or status. | The app sent an old stop. Reload the app. |
| A job can have 8 photos at most. | The job has 8 photos. |
| The picture is too large. | The picture is over 3 MB. Take it again with **Add photo**. |
| The picture could not be read. / Only JPEG and PNG pictures are accepted. | Take the photo again with the camera of the app. |
| Unknown kind of proof. / The proof has no valid key. | The app sent a broken update. Reload the app. Tell the administrator if it repeats. |
| (n) update(s) was not accepted. Tell dispatch. | The server refused queued updates. Tap **Show** to read them. |
| You are offline. Sign out when you have signal. | Wait for signal. |

### 5.7 Tracking Page

| Message | Cause and fix |
|---|---|
| This link is not active | The job date is more than 7 days ago, the link is not complete, or the address opened more than 30 pages in a minute. |
| We are planning your visit | The route is not published yet. |

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| A message is not on this page | Read the Error Log in Desk. Search for titles that start with "RouteWise". |

## 7. Important Notes

- A message problem with email or SMS never stops a dispatcher or a technician. RouteWise logs it as "RouteWise: customer message failed" or "RouteWise: route email failed".
- A road service failure never stops a plan. RouteWise uses estimates and shows **Partly estimated**.
