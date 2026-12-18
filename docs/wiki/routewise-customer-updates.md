# Customer Updates

## 1. Purpose

To define how RouteWise tells customers when the technician comes, and what the customer tracking page shows.

## 2. Scope

A RouteWise Manager turns the feature on. Dispatchers send tracking links by hand when a customer calls.

## 3. Before You Start

- For email: the site has a default outgoing Email Account. Without one, no email goes out.
- For text messages: **SMS Settings** in Desk has a working gateway. RouteWise sends the messages itself. Dispatchers and technicians do not need a role for SMS.
- Each job has a **Contact Email**, or its customer has an email. For text messages, each job has a **Contact Phone**.

## 4. Open the Page

- Guided setup, step **Extras**. See [Guided Setup](routewise-guided-setup.md).
- RouteWise Settings, tab **Customers**. See [RouteWise Settings](routewise-settings.md).

## 5. Procedure

### 5.1 Turn Customer Updates On

1. Open RouteWise Settings, tab **Customers**.
2. Select **Send visit updates to customers**.
3. Set **Arrival window (minutes)**. The guided setup offers 30 minutes, 1 hour, 2 hours and 4 hours. The default is 60.
4. Optional: select **Also send a message when the job is done**.
5. Optional: select **Also send a text message**.
6. Click **Save**.

The feature is off by default.

### 5.2 Know When Messages Go Out

| Event | Message |
|---|---|
| The dispatcher publishes the plan | "(company): your visit is on (day), between (time) and (time)." |
| The dispatcher publishes again, and the window changed | "(company): your visit has a new time. (day), between (time) and (time)." |
| The technician taps **On my way** | "(company): your technician is on the way." |
| The technician taps **Done** | "(company): your visit is complete. Thank you." Only when **Also send a message when the job is done** is on. |

- The company is the company of the job, else the company in RouteWise Settings.
- A customer whose window did not change gets no second message.
- A stop that the technician already reported on gets no publish message.
- The customer gets each message one time only, because a stop status only moves forward.
- Each message has a link to the tracking page. The email shows it as **Follow your visit**.

### 5.3 Know Who Gets the Message

| Channel | Goes to |
|---|---|
| Email | **Contact Email** of the job. If it is empty, the email of the Customer. |
| Text message | **Contact Phone** of the job. Only when **Also send a text message** is on and SMS Settings has a gateway URL. |

A job without an email address gets no email. A message problem never stops the dispatcher or the technician. RouteWise logs the error in the Error Log.

### 5.4 Understand the Arrival Window

1. RouteWise takes the planned arrival of the stop.
2. It adds the minutes of **Running late**, if the technician reported them.
3. It rounds down to the quarter hour.
4. The window starts there and lasts **Arrival window (minutes)**.

For example, a planned arrival at 10:07 with a 60-minute window gives "between 10:00 and 11:00".

### 5.5 Send a Tracking Link by Hand

1. Open **Dispatch** on the day of the job.
2. Click the job.
3. On the job card, click **Tracking link**. The link is copied.
4. Paste the link in your message to the customer.

The link is saved on the job. It stays the same link each time.

### 5.6 Know What the Tracking Page Shows

The tracking page is at `/track/<code>`. It needs no login.

| State of the job | Heading |
|---|---|
| No published stop yet | **We are planning your visit**. "You get a message when the time is set." |
| Scheduled | **Your visit is scheduled**, with the window |
| On the way | **Your technician is on the way**, with the window |
| In progress | **Your technician has arrived** |
| Done | **Your visit is complete** |
| Could not do or Cancelled | **The visit did not take place**. "We will contact you to plan a new time." |

The page also shows:

- The company name.
- The day.
- The first name of the technician.
- The number of visits before this one, for example "2 visit(s) before yours".
- The progress steps: Scheduled, On the way, Arrived, Done.

The page does not show the address, the phone number, or other customers. While the visit is not finished, the page reloads every minute and shows "This page updates by itself." Search engines are told not to index it.

📷 Screenshot placeholder: the tracking page with the window and the progress steps.

### 5.7 Know When a Link Stops Working

- A link stops working 7 days after the job date.
- A link with a wrong code does not work.
- An address that opens more than 30 tracking pages in one minute gets the "not active" page for the rest of that minute.

A link that does not work shows **This link is not active**.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Customers get no email | The site has no default outgoing Email Account, or the job and the customer have no email. Add the account and the email. The **Ready** step shows **Outgoing email**. |
| Customers get no text message | **Also send a text message** is off, SMS Settings has no gateway URL, or the job has no **Contact Phone**. Correct the item. |
| A customer got no second message after a change | The window did not change. This is normal. |
| **This link is not active** | The job date is more than 7 days ago, the link is not complete, or the address opened too many pages. |
| The page shows **We are planning your visit** | The route of the job is not published yet. Publish the plan. |

## 7. Important Notes

- The tracking code is a random code of 32 characters.
- The arrival window follows the plan and **Running late**. It does not follow the live position.
- The tracking page has no map.
