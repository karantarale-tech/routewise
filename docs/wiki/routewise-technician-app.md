# Technician App

## 1. Purpose

To define how a technician installs the RouteWise app on a phone and uses it to follow the route and report progress.

## 2. Scope

RouteWise Technicians use the app each working day. Dispatchers read this page to help technicians.

## 3. Before You Start

- You have a login. The dispatcher or manager gives it to you. See [Technicians](routewise-technicians.md).
- The site uses HTTPS. Without HTTPS, the app does not work offline and does not install.
- The dispatcher published your route.

## 4. Open the Page

1. Open the site address followed by `/routewise/tech` in the phone browser.
2. Log in with your email and password.

The app has three screens:

| Screen | What it shows |
|---|---|
| Today | The day and the jobs done, the map, the **Next stop** card, and the list of all stops |
| Stop | The job details, **Running late?**, **Notes**, **Add photo**, **Signature**, and the status buttons |
| Directions | The turn-by-turn steps of the drive to the stop |

The top bar of Today shows these items:

| Item | Meaning |
|---|---|
| **Offline** | The phone has no signal. The app shows your last copy of the route. |
| **(n) to sync** | Updates wait in the queue. The app sends them when it has signal. |
| **Sign out** button | Signs you out of the app. |

📷 Screenshot placeholder: the Today screen with the map, the Next stop card and the stop list.

## 5. Procedure

### 5.1 Install the App on an iPhone

1. Open `/routewise/tech` in Safari.
2. Tap the Share button.
3. Tap **Add to Home Screen**.
4. Tap **Add**.

### 5.2 Install the App on an Android Phone

1. Open `/routewise/tech` in Chrome.
2. Tap the menu.
3. Tap **Install app** or **Add to Home screen**.
4. Confirm.

The app opens from the home screen like other apps.

### 5.3 Start the Day

1. Open the app.
2. If the app shows **Dispatch sent you this route. Check the stops.**, read the stops and tap **OK**.
3. Read the **Next stop** card: the customer, the address, the arrival time, the drive time and the time window.
4. Allow location access when the phone asks. The dispatcher then sees where you are. Without it, the app still works.

If you have no route today, the app shows your next published route. If you have no route at all, it shows **No route today**. The page updates by itself.

### 5.4 Drive to a Stop

1. Tap **On my way**. The customer can get a message that you are on the way.
2. Tap **Navigate**.
3. Tap **Google Maps**, **Apple Maps** or **Waze**. The map app opens with the stop as destination.
4. When you arrive, tap **I have arrived**.

To see the steps of the drive in RouteWise, open the stop and tap **Directions**. To call the customer, tap **Call**.

### 5.5 Finish a Job

1. Tap **Finish job** on the **Next stop** card, or tap the stop in the list.
2. Optional: type what you did in **Notes**.
3. Optional: tap **Add photo** and take a photo. Do this again for more photos.
4. Optional: tap **Signature**. Type the **Name of the person who signs**. Let the customer sign in the box.
5. Tap **Done**.

The signature is saved when you tap **Done**. If you tap **Done** with no note, the job keeps its existing notes.

Photo rules:

- JPEG or PNG only.
- At most 8 photos for each job.
- At most 3 MB for each picture. The app makes each photo smaller before it sends it.

### 5.6 Report That You Could Not Do a Job

1. Open the stop.
2. Optional: type the details in **Notes**.
3. Tap **Could not do**.
4. Under **Why?**, tap a reason: **Customer not home**, **Cannot access the site**, **Missing parts**, **Needs another visit**, or **Other**.
5. Tap **Confirm**.

RouteWise saves the reason and your note on the job.

### 5.7 Report That You Are Late

1. Open the stop.
2. Under **Running late?**, tap **15 min**, **30 min** or **60 min**.

The Dispatch screen shows the minutes late. The tracking page of the customer moves the arrival window by the same time. Without signal, the app keeps the update and sends it later.

### 5.8 Understand the Status Buttons

| Button | Stop status | Job status |
|---|---|---|
| **On my way** | On the way | On the way |
| **I have arrived** | Arrived | In progress. The time is the actual start. |
| **Done** | Done | Done. The time is the actual end. |
| **Could not do** | Could not do | Could not do, with the reason. |

- A stop status only moves forward: On the way, then Arrived, then Done or Could not do.
- Done and Could not do are final.
- A second tap on the same button, or a tap on an earlier status, is ignored.
- The customer gets each message one time only.

### 5.9 Work Without Signal

The app works without signal. It does these things:

1. It shows your last copy of the route and the badge **Offline**.
2. It keeps each status change, photo, signature and late report in a queue on the phone. The badge **(n) to sync** shows the number.
3. It sends the queue in order when the signal comes back. It also tries every minute.
4. It saves the time of each tap. The server uses that time, not the time of sending.

Rules of the queue:

- An update is never dropped without a message.
- If your session expired, the app keeps the queue and opens the login page. After you log in, it sends the queue.
- Each update follows its job. It still applies after the dispatcher edits your route.
- On a shared phone, each user has a separate route copy and a separate queue. The app never shows or sends one user's work as another user.

### 5.10 Read Refused Updates

If the server refuses an update, the app shows a red line, for example "1 update was not accepted. Tell dispatch."

1. Tap **Show** to see the list.
2. Read the job and the reason of each refused update.
3. Tell the dispatcher.
4. Tap **Dismiss** to remove an update from the list.

### 5.11 Sign Out

1. Make sure that the phone has signal.
2. Tap the **Sign out** button in the top bar.

The app removes your route copy and its offline pages from the phone. Updates that were not sent stay. The app sends them after your next login.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| **No route today** | The dispatcher did not publish a route for you. Ask the dispatcher. |
| You are not set up as a technician. | Your login is not linked to an active Technician. Ask the manager. |
| This is not your route. | The route belongs to another technician, or it is not published. Reload the app. |
| This job is no longer on your route. | The dispatcher moved the job. Reload the app. The update shows in the refused list. |
| This stop is no longer on your route. | The stop was removed from your route. Go back to Today. |
| A job can have 8 photos at most. | Do not add more photos to this job. |
| Only JPEG and PNG pictures are accepted. | Take the photo with the camera of the app. |
| The picture is too large. | The picture is over 3 MB. Take the photo again with **Add photo**. |
| That picture could not be read. | Take the photo again. |
| Pick a reason first. | Tap a reason under **Why?** before **Confirm**. |
| You are offline. Sign out when you have signal. | Wait for signal, then sign out. |
| The app does not install, or does not work offline | The site does not use HTTPS. Tell the administrator. |
| The dispatcher does not see your position | Location access is off, or the app is closed. Allow location access and keep the app open. |

## 7. Important Notes

- You see only your own published routes and their jobs.
- You can change only the status of the stops on your own route. You cannot move jobs.
- The app reports your position at most every 30 seconds, only while it is open and only on the day of the route. RouteWise keeps the last position for 15 minutes. It stores no location history.
- A reload of a stop page works, also without signal.
