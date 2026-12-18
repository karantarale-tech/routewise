# Guided Setup

## 1. Purpose

To define how to set up RouteWise with the guided setup page, step by step.

## 2. Scope

A RouteWise Manager or a System Manager does this once, after the install. The manager can open the page again later to change a step.

## 3. Before You Start

- RouteWise is installed. See [Install RouteWise](routewise-install.md).
- The site has a Company.
- Decide which road service to use. See [Roads and Maps](routewise-roads-and-maps.md).
- For customer emails and route emails, the site needs a default outgoing Email Account.
- Optional: a Holiday List with the weekly days off and the public holidays.

## 4. Open the Page

1. Open `/routewise/setup`, or click **Setup** in the RouteWise top bar.
2. In Desk, you can also click **Guided setup** in the RouteWise sidebar, or **Open guided setup** on the RouteWise Settings form.

The page has three parts:

| Part | What it shows |
|---|---|
| Step list (left) | The 11 steps. Each step has a mark and a one-line summary of what is saved. A green mark means done. An amber mark means it needs attention. The list shows on wide screens only. |
| Step (center) | The fields of the step, **Back**, and **Next**. The top line shows **Step N of 11**. |
| Map (right) | The depots, a test route, or the pin you place. It shows on wide screens only. |

Each step saves when you click **Next**. You can close the page and continue later. The page opens at the step where you stopped.

📷 Screenshot placeholder: the guided setup page with the step list, a step, and the map.

## 5. Procedure

### 5.1 Step 1: Welcome

1. In **Company**, select the company.
2. In **Country code**, type two letters, for example `US`. Address search uses it.
3. In **Distance units**, select `km` or `mi`.
4. In **Time format**, select `24 h` or `12 h`.
5. Click **Next**.

### 5.2 Step 2: Map & Roads

1. Select a road service:

   | Choice | Value saved |
   |---|---|
   | **OpenRouteService** | OpenRouteService |
   | **Your own Valhalla server** | Valhalla |
   | **Your own OSRM server** | OSRM |
   | **Google Maps** | Google Maps |
   | **Straight-line estimates** | Estimates only |

2. If you selected OpenRouteService, type the key in **API key**. Click **Get a free key** to make an account.
3. If you selected Google Maps, type the key in **Google API key**. Set **Monthly limit (matrix elements)**. Optional: select **Draw Google's route lines on the map**.
4. If you selected Valhalla or OSRM, type the address of your server in **Server URL**.
5. If you selected **Straight-line estimates**, you can set **Estimate speed (km/h)** and **Detour factor**.
6. Click **Test roads**. RouteWise asks the road service for one test route.
7. Make sure that the page shows **Road route found** and a route on the map.
8. Under **Map**, select **OpenFreeMap** or **Google Maps**.
9. If you selected OpenFreeMap, select a **Map style**: Positron, Liberty or Bright.
10. If you selected Google Maps for the map, do these steps:
    1. Type a separate key in **Google key for the map**.
    2. Select the **Map type**: Roadmap, Satellite, Hybrid or Terrain.
    3. Set **Monthly limit (map tiles)**.
    4. Optional: type **Google logo image address (optional)**.
    5. Click **Test map**.
11. Click **Next**. If you selected **Straight-line estimates**, confirm the message.

**Test roads** tries one time, with no retries, so it answers inside one web request. A key that you leave empty keeps the saved key. The page shows the last 4 characters of a saved key.

### 5.3 Step 3: Traffic

1. Select a traffic mode:

   | Choice | Value saved |
   |---|---|
   | **No traffic** | Off |
   | **I set the slow-downs** | Manual |
   | **HERE typical traffic** | HERE typical traffic |
   | **Google typical traffic** | Google typical traffic |

2. If you selected **I set the slow-downs**, do these steps:
   1. Click **Use typical rush hours** for a start: 07:00 to 09:00 at ×1.3, and 16:00 to 18:30 at ×1.4.
   2. Click **Add a period** to add a row.
   3. In each row, set the start time, the end time and the slow-down. A slow-down is from 1 to 3.
   4. Click **Remove** to delete a row.
3. If you selected HERE or Google, do these steps:
   1. Type the key in **HERE API key** or **Google API key**. The Google key is the same key as for the road service.
   2. Select the **Time step**: 30, 60 or 120 minutes.
   3. Click **Update from HERE** or **Update from Google**.
4. Select or clear **Weekdays only**. When it is on, weekends are planned at free flow.
5. Click **Next**.

### 5.4 Step 4: Depots

A depot is where technicians pick up parts. Most technicians start and end the day there.

1. In **Name**, type the depot name.
2. In **Address**, type at least 3 characters and select a result.
3. If the pin is not in the correct place, click the map or drag the pin.
4. Click **Add depot**.
5. Do steps 1 to 4 again for each depot.
6. Click **Next**. **Next** is available after you add one depot.

### 5.5 Step 5: Working Day

These are the default hours of every technician.

1. Set **Day starts** and **Day ends**.
2. Set **Break length (minutes)**. 0 means no break.
3. Set **Longest overtime (minutes)**.
4. Set **Break starts no earlier than** and **Break starts no later than**.
5. In **Holiday list**, select a list. Click **Create a holiday list** to make one in Desk.
6. Click **Next**.

### 5.6 Step 6: Skills & Job Types

1. Click a trade template to add its skills and job types: **HVAC**, **Plumbing**, **Electrical**, **Appliance repair**, **Pest control**, **Facilities**, or **Blank**.
2. To add one skill, type it in **Add a skill** and click **Add**.
3. To change job types, click **Service Job Type**. Desk opens.
4. Click **Next**. **Next** is available after you add one skill.

### 5.7 Step 7: Technicians

1. If HRMS or ERPNext has active employees, click an employee under **Import from Employees** to add a row.
2. Click **Add a technician** for each other person.
3. In each row, do these steps:
   1. Type the **Full name**.
   2. Type the **Login email (optional)**. RouteWise makes a login for this email.
   3. Select the depot.
   4. Select **Starts and ends at the depot** or **Starts and ends at home**.
   5. Select the vehicle type, if the site has vehicle types.
   6. Click each skill that the person has.
4. Click **Remove** to delete a row.
5. Click **Save and continue**.

For each login email, RouteWise makes a Website User with the role RouteWise Technician and sends a welcome email. If the user exists, RouteWise uses it. Add home addresses later on the Technician form in Desk. Until then, the depot is used. See [Technicians](routewise-technicians.md).

### 5.8 Step 8: Extras

All extras are optional. You can change them later in RouteWise Settings.

1. Select **Plan tomorrow automatically** and set the time. See [Automation](routewise-automation.md).
2. If you select it, you can also select **Publish it too**.
3. If HRMS is installed, you can select **Read approved leave from HRMS**.
4. Select **Send visit updates to customers** to send messages to customers. Select the **Arrival window**: 30 min, 1 hour, 2 hours or 4 hours.
5. If you select it, you can also select **Also when the job is done** and **Also send a text message**.
6. Click **Next**.

If the site has no outgoing email account, the page shows a warning and the link **Add one in Desk**. See [Customer Updates](routewise-customer-updates.md).

### 5.9 Step 9: Planning Style

1. Click a style: **Balanced**, **Least driving**, **Important jobs first** or **Fair workload**.
2. Optional: click **Fine-tune with sliders** and move the five sliders. The style becomes Custom.
3. Click **Next**.

The style is the default for new plans. A dispatcher can change it for one day. See [Planning Rules](routewise-planning-rules.md).

### 5.10 Step 10: Jobs

1. Click **New job** to add one job in Desk.
2. Click **Open Data Import** to import a spreadsheet of Service Jobs.
3. In **Default job type**, select the job type for jobs made from Sales Orders.
4. Click **Next**.

See [Jobs](routewise-jobs.md).

### 5.11 Step 11: Ready

The page runs a check of the setup. Each line is green or amber. An amber line does not stop you, but it changes the plan.

| Check | Amber when | Message | **Fix** opens |
|---|---|---|---|
| **Road service** | The road service is Estimates only | Travel times are estimates. Connect a road service for real roads. | Step 2 |
| **Road service** | The last check failed | The road service is not answering: (message) | Step 2 |
| **Traffic** | Traffic is on, with no slow-downs | Traffic is on but no slow-downs are set. Add them, or update from the provider. | Step 3 |
| **Outgoing email** | No default outgoing Email Account | No outgoing email account. Technicians get no email from RouteWise. (With customer updates on: Technicians and customers get no email.) | Email Account in Desk |
| **Depot with a map pin** | No depot has a pin | Add a depot and place it on the map. | Step 4 |
| **Skills and job types** | No skill or no job type | Add skills and job types, or pick an industry template. | Step 6 |
| **Technicians with a login** | No technician has a user | Add technicians and give them a login for the app. | Step 7 |
| **Jobs have map pins** | An open job has no pin | (number) open jobs have no map pin. | The Service Job list in Desk |
| **Holiday list** | No default holiday list | No holiday list: weekends and holidays will be planned. | Step 5 |

1. Read each line.
2. Click **Fix** on an amber line to correct it.
3. Click **Plan your first day**.

RouteWise marks the setup as complete and opens **Dispatch**.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Only a RouteWise Manager can change the setup. | The user is not a RouteWise Manager or a System Manager. Give the user the role. |
| Enter the Valhalla URL. / Enter the OSRM URL. | **Server URL** is empty. Type the address of your server. |
| Enter the Google API key. | **Google API key** is empty. Type the key. |
| OpenRouteService refused the API key (...) | The key is wrong, switched off, or over its limit. Check the key on openrouteservice.org. |
| The Google key for the map must be a different key from the Google API key. | Make a second Google key for the map only. |
| Address search is not available | No address search service answered. Try again later, or click the map to place the pin. |
| Check the times: the day must end after it starts, and the break window must end after it starts. | Correct the times on step 5. |
| Each period must end after it starts. | Correct the traffic row on step 3. |
| A slow-down is between 1 and 3. | Correct the factor on step 3. |
| There is no starter template named (name). | Select a template from the list. |

See [Troubleshooting](routewise-troubleshooting.md) for more.

## 7. Important Notes

- Map pins are looked up automatically only after the setup is complete. The automatic plan also needs a complete setup. Click **Plan your first day** on step 11.
- Search-as-you-type on this page does not use the public Nominatim server. Its usage policy does not allow it. RouteWise uses Photon, OpenRouteService, or your own search server.
- Fields that only matter for one choice show only for that choice.
- Every setting is also on the RouteWise Settings form. See [RouteWise Settings](routewise-settings.md).
