# Technicians

## 1. Purpose

To define how to set up technicians, their hours, skills, vehicles, time off, and their login for the technician app.

## 2. Scope

A RouteWise Manager sets up technicians. A dispatcher can change technicians and add time off.

## 3. Before You Start

- At least one depot exists.
- The skills exist. See [Guided Setup](routewise-guided-setup.md), step 6.
- For the HRMS leave reader, HRMS is installed and the technician is linked to an Employee.

## 4. Open the Page

1. In Desk, open the **RouteWise** sidebar.
2. Click **Technician**, **Vehicle Type** or **Unavailability**.

The Technician form has two tabs:

| Tab | Contents |
|---|---|
| **General** | Name, active, depot, login, employee, color, skills, vehicle type, job limit |
| **Working day** | Where the day starts and ends, and the working hours |

The Technician list shows **Active** or **Not active** for each technician.

📷 Screenshot placeholder: the Technician form, tab Working day, with Use my own hours on.

## 5. Procedure

### 5.1 Add a Technician

1. Open the Technician list and click **Add Technician**.
2. Type the **Technician Name**.
3. Make sure that **Active** is on.
4. Select the **Depot**.
5. Select the **User**. See section 5.2.
6. Optional: select the **Employee**.
7. Optional: pick a **Color**. Empty means RouteWise picks a color.
8. In **Skills**, add a row for each skill.
9. Optional: select the **Vehicle Type**.
10. Optional: set **Max Jobs Per Day**. 0 means no limit.
11. Click **Save**.

You can also add technicians on the guided setup page, step **Technicians**.

| Field | What it does |
|---|---|
| **Technician Name** | The name. It is also the record name. |
| **Active** | An inactive technician is never planned. |
| **Depot** | The depot of the technician. A technician belongs to one depot. |
| **User** | The login for the technician app. |
| **Employee** | Necessary for the HRMS leave reader. |
| **Color** | The route color on the map. Empty means picked automatically. |
| **Skills** | What the technician can do. |
| **Vehicle Type** | The vehicle. It sets the road profile and the speed factor. |
| **Max Jobs Per Day** | 0 means no limit. |

### 5.2 Make the Technician Login

A technician uses a Website User. A Website User has no Desk access.

1. Open the User list in Desk and click **Add User**.
2. Type the email, the first name and the last name.
3. Set **User Type** to Website User.
4. Click **Save**.
5. Open the Technician and select this user in **User**.
6. Click **Save**.

When you save the Technician, RouteWise gives the user the role RouteWise Technician. The guided setup does all of these steps when you type a **Login email (optional)**. It also sends a welcome email.

The technician then opens `/routewise/tech` on the phone. See [Technician App](routewise-technician-app.md).

### 5.3 Set Where the Day Starts and Ends

1. Open the tab **Working day**.
2. In **Start From**, select Depot or Home.
3. In **End At**, select Depot or Home.
4. If you selected Home, select the **Home Address**.
5. Click **Save**.
6. If the home address has no pin, click **RouteWise > Set map pin** and place the pin. See [Jobs](routewise-jobs.md), section 5.6.

**Home Latitude** and **Home Longitude** come from the home address. Until the home has a pin, RouteWise uses the depot and shows "No home pin yet. The depot is used until you set one."

### 5.4 Give a Technician Own Hours

By default, a technician uses the hours in RouteWise Settings, tab **Working day**.

1. Open the tab **Working day**.
2. Select **Use my own hours**.
3. Set the fields that differ from the defaults:

   | Field | What it does |
   |---|---|
   | **Holiday List** | Days off of this technician. It wins over the depot list and the default list. |
   | **Work Start**, **Work End** | The shift. |
   | **Break Minutes** | The length of one break. 0 means no break. |
   | **Break starts after**, **Break starts before** | The break must start inside this range. |
   | **Longest overtime (min)** | How long the route may run past the shift end. |

4. Click **Save**.

An empty field uses the default from RouteWise Settings.

### 5.5 Understand the Break

- A route has one break when **Break Minutes** is more than 0.
- The break starts between **Break starts after** and **Break starts before**.
- The break is never in the middle of a job. RouteWise puts it in a wait when it fits, else before the next job.

### 5.6 Set Up Vehicle Types

1. Open the Vehicle Type list and click **Add Vehicle Type**.
2. Type the **Vehicle Type Name**.
3. Select the **Road Profile**: Car or Truck. Truck uses truck road rules where the road service supports them.
4. Set the **Speed Factor**. 1.0 is normal speed. 1.2 is 20 % slower.
5. If the profile is Truck, you can type **Height (m)** and **Weight (t)**.
6. Click **Save**.

RouteWise stores **Height (m)** and **Weight (t)**, but no road engine uses them yet.

A job with a vehicle type goes only to a technician with the same vehicle type.

### 5.7 Add Time Off

1. Open the Unavailability list and click **Add Unavailability**.
2. Select the **Technician**.
3. Select the **Reason**: Leave, Training, Maintenance or Other.
4. Set **From** and **To**.
5. Click **Save**.

The planner uses the time off in this way:

| Time off | Effect |
|---|---|
| A full day | The technician is not on the plan that day. |
| At the start or at the end of the day | The shift is shorter. |
| In the middle of the day | Not planned around. The plan shows the note "Mid-day unavailability is not planned around". |

### 5.8 Read Leave from HRMS

1. Link the technician to an **Employee**.
2. In RouteWise Settings, tab **Automation**, select **Read leave from HRMS**.
3. Click **Save**.

RouteWise reads each approved and submitted Leave Application of the employee. A full-day leave removes the technician from the day. A half-day leave on the plan day takes the second half of the shift.

### 5.9 Change Hours for One Day

1. Open the Route Plan of the day in Desk.
2. In **Technicians in this plan**, find the technician.
3. Clear **Include** to leave the technician out of this day.
4. Set **Work Start** and **Work End** to change the hours of this day only.
5. Click **Save**.

The column **Note** shows why a technician does not work, for example "Not working (holiday or unavailable)".

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Work start must be before work end. | Correct **Work Start** and **Work End**. |
| The break window must end after it starts. | **Break starts before** is earlier than **Break starts after**. Correct the times. |
| The end must be after the start. | On the Unavailability, **To** is before **From**. Correct the times. |
| No home pin yet. The depot is used until you set one. | The home address has no pin. Set the pin. |
| The technician is not on the plan | The technician is not active, has a holiday, has a full day off, or **Include** is off on the plan. |
| You are not set up as a technician. | The user has no active Technician record. Link the user on an active Technician. |
| Publish says that technicians have no login | The Technician has no **User**. Add a login. See section 5.2. |

## 7. Important Notes

- RouteWise looks for the holiday list in this order: the technician list (with **Use my own hours**), the depot list, the default list in RouteWise Settings.
- When you change the **User** of a technician, RouteWise updates the user on the existing routes.
- A shift cannot go past midnight.
