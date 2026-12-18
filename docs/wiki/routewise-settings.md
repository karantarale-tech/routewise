# RouteWise Settings

## 1. Purpose

To define each field of the RouteWise Settings form: what it does, its default, and when it shows.

## 2. Scope

A RouteWise Manager or a System Manager changes these settings. A dispatcher can read them.

## 3. Before You Start

- Most settings are also on the guided setup page. The guided setup is easier for the first setup. See [Guided Setup](routewise-guided-setup.md).
- A field that only matters for one choice shows only for that choice. The column **Shows when** gives the condition.

## 4. Open the Page

1. In Desk, open the **RouteWise** sidebar.
2. Click **RouteWise Settings**.

The form has the tabs **General**, **Roads and map**, **Working day**, **Planning**, **Traffic**, **Customers**, and **Automation**.

The form has these buttons:

| Button | Shows when | What it does |
|---|---|---|
| **Open guided setup** | Always | Opens `/routewise/setup` in a new tab. |
| **Test roads** | Always | Asks the saved road service for a test route. Shows the minutes and the distance, or the error. |
| **Roads > Clear saved road times** | Always | Asks for a confirmation. Then RouteWise forgets every saved road time and raises **Road Data Version**. |
| **Traffic > Use typical rush hours** | **Traffic** is not Off | Replaces the slow-down table with 07:00 to 09:00 at 1.3, and 16:00 to 18:30 at 1.4. Save the form after. |
| **Traffic > Update from HERE** | **Traffic** is HERE typical traffic | Asks HERE for typical slow-downs for the whole working day. |
| **Traffic > Update from Google** | **Traffic** is Google typical traffic | Asks Google for typical slow-downs for the whole working day. |

📷 Screenshot placeholder: the RouteWise Settings form with the tabs and the Roads and Traffic buttons.

## 5. Procedure

### 5.1 Change a Setting

1. Open the tab.
2. Change the field.
3. Click **Save**.

### 5.2 Tab: General

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Company** | The default company | Always | The company of new plans and of customer messages. |
| **Default Depot** | Empty | Always | The depot that the Dispatch screen opens first. Jobs from Sales Orders get this depot. |
| **Default Job Type** | Empty | Always | Used for jobs made from Sales Orders: gives the duration and skills. |
| **Country Code** | Empty | Always | Two letters, for address search. Example: US. Also used for the Google map region. |
| **Units** | km | Always | How distances are shown: km or mi. |
| **Time Format** | 24 h | Always | 24 h or 12 h. |

### 5.3 Tab: Roads and Map, Section: Road Service

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Road Engine** | Estimates only | Always | OpenRouteService, Valhalla, OSRM, Google Maps, or Estimates only. See [Roads and Maps](routewise-roads-and-maps.md). |
| **OpenRouteService API key** | Empty | **Road Engine** is OpenRouteService | The key from openrouteservice.org. Stored as a password. |
| **Server URL** | Empty | **Road Engine** is OpenRouteService, Valhalla or OSRM | The address of your own server. For OpenRouteService, leave it empty to use the hosted service. RouteWise clears it when you change **Road Engine**, and when **Road Engine** is Google Maps or Estimates only. |

### 5.4 Tab: Roads and Map, Section: Google Maps

The section shows when **Road Engine** is Google Maps, or **Traffic** is Google typical traffic.

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Google API key** | Empty | The section shows | The server key from Google Cloud, with the Routes API on. Stored as a password. RouteWise sends it only to Google. |
| **Monthly limit (matrix elements)** | 9000 | The section shows | RouteWise stops asking Google when this many matrix elements were used in a month. 0 means no limit. |
| **Draw Google's route lines** | Off | **Road Engine** is Google Maps | Off: route lines are straight, and only the times come from Google. On: Google's lines are drawn with "Route lines © Google". |

### 5.5 Tab: Roads and Map, Section: Road Service Status

These fields are read-only. RouteWise sets them after each road request and after **Test roads**.

| Field | What it shows |
|---|---|
| **Working** | On when the last request worked. |
| **Last checked** | The date and time of the last request. |
| **Last message** | The last answer or error. |

### 5.6 Tab: Roads and Map, Section: Advanced

The section is closed by default. Click its title to open it.

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Matrix block size** | 0 | **Road Engine** is Valhalla or OSRM | 0 means automatic: the limit of the road service. A higher value is for a Valhalla or OSRM server with a raised limit. For Google, a value can only make the block smaller than 625 elements. |
| **Request Timeout Sec** | 30 | Always | Seconds to wait for an answer from a road or traffic service. |
| **Road Data Version** | 1 | Always (read-only) | **Roads > Clear saved road times** raises it. A new version starts with no saved road times. |
| **Estimate speed (km/h)** | 40 | Always | Used only when roads are not available. RouteWise learns it from your road service, at most once a week. |
| **Estimate detour factor** | 1.3 | Always | Used only when roads are not available. Roads are longer than a straight line. RouteWise learns it from your road service. |

### 5.7 Tab: Roads and Map, Section: Map

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Map** | OpenFreeMap | Always | OpenFreeMap (free, no limits) or Google Maps (a small free amount, then paid). |
| **Map Style** | Positron | **Map** is not Google Maps | The light style: Positron, Liberty or Bright. |
| **Dark Map Style** | Dark | **Map** is not Google Maps | The dark style: Dark or Fiord. |
| **Own map style URL** | Empty | **Map** is not Google Maps | The style URL of your own tile server. It replaces both styles. |
| **Google map type** | roadmap | **Map** is Google Maps | roadmap, satellite, hybrid or terrain. |
| **Google key for the map** | Empty | **Map** is Google Maps | A separate browser key, limited to the Map Tiles API and to your website address. Every RouteWise user can see this key. RouteWise refuses the same key as **Google API key**. |
| **Monthly limit (map tiles)** | 90000 | **Map** is Google Maps | When this many tiles were loaded in a month, every map goes back to OpenFreeMap. 0 means no limit. |
| **Google logo image address (optional)** | Empty | **Map** is Google Maps | The address of Google's logo on your site. Without it, the words "Google Maps" show. |

### 5.8 Tab: Roads and Map, Section: Address Search

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Geocoder** | Automatic | Always | Automatic, OpenRouteService, Photon or Nominatim. See [Roads and Maps](routewise-roads-and-maps.md). |
| **Own search server URL** | Empty | **Geocoder** is not Automatic | The address of your own Photon or Nominatim server. |

### 5.9 Tab: Working Day

These are the defaults for every technician. A technician can have own hours. See [Technicians](routewise-technicians.md).

| Field | Default | What it does |
|---|---|---|
| **Work Start** | 08:00 | The start of the shift. |
| **Work End** | 17:00 | The end of the shift. |
| **Longest overtime (min)** | 60 | How long a route may run past the shift end. A hard limit. |
| **Break Minutes** | 30 | The length of one break. 0 means no break. |
| **Break starts after** | 12:00 | The earliest start of the break. |
| **Break starts before** | 13:30 | The latest start of the break. |
| **Default Holiday List** | Empty | Days on this list are not planned. A depot or technician list wins over it. |

### 5.10 Tab: Planning

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Planning Style** | Balanced | Always | The default style of new plans: Balanced, Least driving, Important jobs first, Fair workload, or Custom. |
| **Solver time limit (s)** | 0 | Always | 0 means automatic: 10 to 120 seconds, more for bigger days. |

Section **Fine-tune** shows when **Planning Style** is Custom:

| Field | Default | What a higher value does |
|---|---|---|
| **Less driving** | 5 | Less total driving. |
| **Important jobs first** | 5 | Dropping a job costs more. High-priority jobs cost most. |
| **Avoid overtime** | 5 | Overtime costs more. |
| **Share work evenly** | 3 | Routes that end much later than the average cost more. |
| **Use preferred technician** | 3 | A job on a technician who is not its preferred technician costs more. |

Each value is from 0 to 10. See [Planning Rules](routewise-planning-rules.md).

### 5.11 Tab: Traffic

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Traffic** | Off | Always | Off, Manual, HERE typical traffic, or Google typical traffic. |
| **Weekdays only** | On | **Traffic** is not Off | On: weekends are planned at free flow. |
| **HERE API key** | Empty | **Traffic** is HERE typical traffic | A free key from platform.here.com, with Matrix Routing on. One update uses about 350 HERE transactions. |
| **Time step (minutes)** | 60 | **Traffic** is HERE or Google typical traffic | 30, 60 or 120. The provider is asked once for each step. |
| **Last updated from the traffic service** | Empty | **Traffic** is HERE or Google typical traffic | Read-only. The time of the last update. |
| **Slow-down by time of day** | Empty | **Traffic** is not Off | The table of periods. |

The table **Slow-down by time of day** has these columns:

| Column | What it does |
|---|---|
| **From** | The start of the period. |
| **To** | The end of the period. |
| **Slow-down (x)** | 1.3 means drives take 30 % longer than at free flow. Default 1.3. |
| **Source** | Read-only. Manual, HERE or Google. |

A time with no row is planned at free flow.

### 5.12 Tab: Customers

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Send visit updates to customers** | Off | Always | An email when the visit is scheduled and when the technician is on the way. Each message has a link to the tracking page. |
| **Arrival window (minutes)** | 60 | **Send visit updates to customers** is on | The length of the window that the customer sees. |
| **Also send a message when the job is done** | Off | **Send visit updates to customers** is on | A message after the technician taps **Done**. |
| **Also send a text message** | Off | **Send visit updates to customers** is on | Also sends each message as SMS. Needs a gateway in SMS Settings and a phone number on the job. |

See [Customer Updates](routewise-customer-updates.md).

### 5.13 Tab: Automation

| Field | Default | Shows when | What it does |
|---|---|---|---|
| **Plan tomorrow automatically** | Off | Always | RouteWise plans the next day by itself. |
| **Plan at** | 19:00 | **Plan tomorrow automatically** is on | The earliest time of the automatic plan. |
| **Publish it too** | Off | **Plan tomorrow automatically** is on | Publishes the automatic plan after it succeeds. |
| **Read leave from HRMS** | Off | HRMS is installed | Approved leave removes the technician from the day, or shortens the day. |

See [Automation](routewise-automation.md).

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| The Google key for the map must be a different key from the Google API key. (...) | **Google key for the map** is the same as **Google API key**. Make a second key for the map. |
| **Server URL** is empty after a save | You changed **Road Engine**, or the engine is Google Maps or Estimates only. Type the address of the new server again. |
| **Matrix block size** does not show | It shows for Valhalla and OSRM only. |
| **Read leave from HRMS** does not show | HRMS is not installed. |
| A map shows "The monthly Google map limit is reached. The free map is shown." | **Monthly limit (map tiles)** is reached. Raise it, or wait for the next month. |

## 7. Important Notes

- The keys in password fields are stored encrypted. The form shows them as dots.
- **Clear saved road times** makes the next plans ask the road service again. With a paid service, this costs requests.
- Some fields are hidden on the form and used by RouteWise only: **Estimates learned on**, **Setup Complete**, and **Setup Step**.
