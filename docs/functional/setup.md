# Setup

A RouteWise Manager configures RouteWise on the setup page at `/routewise/setup`. The page has ten steps. Each step saves when you click **Next**, so you can stop and continue later. The list on the left shows a one-line summary of each step. An amber mark means the step needs attention.

Every setting has a working default. RouteWise needs no site configuration keys and no extra workers.

## The steps

| Step | What you decide |
|---|---|
| 1. Welcome | The company, the country, and the units (km or mi, 24 h or 12 h). |
| 2. Map and roads | The road service, its key or server address, and the map style. **Test roads** checks the service and draws a test route. |
| 3. Depots | Each depot and its map pin. Search an address, then click the map to move the pin. |
| 4. Working day | Default hours, break, longest overtime, and holiday list. |
| 5. Skills and job types | Skills and job types. A trade template fills in a start: HVAC, Plumbing, Electrical, Appliance repair, Pest control, Facilities, or Blank. |
| 6. Technicians | Name, email, skills, depot, and where the day starts and ends. RouteWise invites each email as a user. Employees can be imported. |
| 7. Extras | The automatic plan for tomorrow, automatic publish, and the HRMS leave reader. |
| 8. Planning style | The default style. The five sliders are optional. |
| 9. Jobs | Jobs one by one, or a spreadsheet import. The default job type for jobs made from Sales Orders. |
| 10. Ready | A health check of the whole setup, with a fix for each amber item. |

## Working day settings

These are the defaults. A technician can have their own values when **Custom hours** is on in the Technician record. A Route Plan can also change one technician's hours for that day only.

| Setting | Meaning |
|---|---|
| Work start, work end | The normal shift. |
| Max overtime | How long a shift may run past its end. A hard limit. |
| Break minutes | The length of one break. 0 means no break. |
| Break after, break before | The break must start inside this range. |
| Holiday list | Days off. The technician's list wins, then the depot's, then this default. |

## Technician settings

| Setting | Meaning |
|---|---|
| Active | An inactive technician is never planned. |
| Depot | The depot the technician belongs to. |
| User | The ERPNext login for the phone app. |
| Employee | Needed for the HRMS leave reader. |
| Skills | What the technician can do. |
| Vehicle type | Car or truck, with a speed factor. |
| Max jobs per day | 0 means no limit. |
| Start from, end at | Depot or Home. Home needs a home address with a pin. |
| Color | The route color on the map. RouteWise picks a colorblind-safe color when this is empty. |

## Unavailability

Add an **Unavailability** record when a technician is away for part of a day or more (leave, training, maintenance). Approved HRMS Leave Applications count too, when the leave reader is on.

- Time off at the start or the end of the day makes the shift shorter.
- A full day off removes the technician from that day.
- A half-day leave is taken as the second half of the shift.
- Time off in the middle of the day is not planned around. The plan shows a note on that technician.

## Planning style defaults

The style set here is the default for new Route Plans. A dispatcher can change the style for one plan. See [Planning a day](planning-a-day.md).
