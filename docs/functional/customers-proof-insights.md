# Customer updates, proof of service, live position and insights

## Customer updates

RouteWise can tell the customer when the technician comes. The feature is off by default.

To turn it on, open the setup page, go to **Extras**, and select **Send visit updates to customers**. You can also set it in RouteWise Settings on the **Customers** tab.

| Event | Message |
|---|---|
| The dispatcher publishes the plan | "Your visit is on Tuesday 12 November, between 10:00 and 11:00." |
| The dispatcher publishes again and the time changed | "Your visit has a new time." |
| The technician taps **On my way** | "Your technician is on the way." |
| The technician taps **Done** | "Your visit is complete." Only when **Also when the job is done** is on. |

A customer whose time did not change gets no second message.

RouteWise sends email through the site's default outgoing Email Account. Without one, no message goes out. The **Ready** step of the setup shows this as **Outgoing email**.

### Who gets the message

The email goes to **Contact Email** on the Service Job. If that field is empty, RouteWise uses the email of the Customer. A job without an email gets no email.

A text message needs three things: **Also send a text message** is on, SMS Settings in Desk has a gateway, and the job has a phone number.

### The arrival window

The customer sees a window, not an exact time. The window starts on the quarter hour at or before the planned arrival. Its length is the **Arrival window** setting: 30 minutes, 1 hour, 2 hours or 4 hours. The default is 1 hour.

When the technician reports a delay with **Running late**, the window on the tracking page moves by that delay.

### The tracking page

Each message has a link to a public page. The page shows:

- the company name;
- the day and the arrival window;
- the first name of the technician;
- the number of visits before this one;
- the progress: Scheduled, On the way, Arrived, Done.

A dispatcher can copy the link of a planned job from the job card on the Dispatch screen: click **Tracking link**.

The page shows no address, no phone number and no other customer. It updates every minute. The link has a random 32-character secret, and it stops working 7 days after the visit. An address that opens more than 30 tracking pages in a minute gets the "not active" page.

## Proof of service

On the Stop screen the technician can add proof before tapping **Done**:

- **Add photo** opens the camera. A job can have 8 photos.
- **Signature** opens a box to sign in, with a field for the name of the person who signs.

RouteWise stores the pictures as private files on the Service Job. The signature and the name also show on the **Result** tab of the job. Without a signal, the phone keeps the pictures and sends them later.

## Live position

While a technician has the app open on the day of the route, the phone reports its position every 30 seconds at most. The Dispatch map shows each technician as a dot in the route color.

RouteWise keeps the last position for 15 minutes and then drops it. It stores no location history. The **Where is everyone?** control still shows the planned positions for a time of day.

The technician must allow location access in the browser. Without it, the app works and Dispatch shows no dot.

## Insights

The **Insights** page shows what was planned against what happened. Pick 7, 30 or 90 days, and a depot.

| Number | Meaning |
|---|---|
| Jobs done | Jobs that technicians marked Done, out of the jobs on published routes |
| On time | Arrivals no more than 15 minutes after the planned arrival, out of the arrivals that technicians recorded |
| Could not do | Jobs that technicians marked Could not do |
| Driving per job | Planned driving time divided by the number of jobs |
| Jobs per route | Jobs divided by the number of published routes |
| Overtime | Planned overtime |

The chart shows the published jobs and the finished jobs for each day. The table has one row for each technician.

Insights count published routes only. A plan that was never published does not count.
