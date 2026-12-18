# Roles and Permissions

## 1. Purpose

To define the RouteWise roles, what each role can do, and which ERPNext rights RouteWise gives at install.

## 2. Scope

A System Manager reads this page before giving roles to users.

## 3. Before You Start

- RouteWise is installed. The install makes the three roles.

## 4. Open the Page

1. In Desk, open the User.
2. Open the section of roles.
3. Select the RouteWise role.
4. Click **Save**.

## 5. Procedure

### 5.1 Pick a Role

| Role | Desk access | What the person does |
|---|---|---|
| RouteWise Manager | Yes | Runs the guided setup and changes RouteWise Settings. Plans and publishes. Can override a rule on the Dispatch screen. |
| RouteWise Dispatcher | Yes | Plans days, changes plans, and publishes them. Reads the settings. |
| RouteWise Technician | No | Uses the technician app only. Sees only own published routes. |

A System Manager can do everything that a RouteWise Manager can do. The Administrator user counts as staff.

### 5.2 Know the Rights on RouteWise Records

| Record | RouteWise Manager | RouteWise Dispatcher | RouteWise Technician |
|---|---|---|---|
| RouteWise Settings | Read, write | Read | None |
| Depot, Service Skill, Service Job Type, Vehicle Type | Read, write, create, delete | Read | None |
| Technician, Unavailability | Read, write, create, delete | Read, write, create | None |
| Service Job | Read, write, create, delete | Read, write, create | Read the jobs of own published routes |
| Route Plan | Read, write, create, delete | Read, write, create | None |
| Technician Route | Read, write, create, delete | Read, write, create | Read own published routes |
| Route Plan Snapshot (undo history) | Read, delete | Read | None |

### 5.3 Know the ERPNext Rights Given at Install

The install gives RouteWise Manager and RouteWise Dispatcher these rights one time:

| ERPNext doctype | Rights |
|---|---|
| Address | Read, write, create |
| Customer | Read |
| Sales Order | Read |
| Holiday List | Read |
| Employee | Read |

A `bench migrate` does not give these rights again. If an administrator removes a right, it stays removed. The uninstall removes the RouteWise roles from these doctypes. See [Install RouteWise](routewise-install.md).

### 5.4 Know the Rules for Technicians

- A technician sees a route only after it is published.
- A technician sees only own routes, and only the jobs on them.
- A technician can change only the status of the stops on own routes, add proof, and report a delay. A technician cannot move jobs.
- The RouteWise tile, the map, and the map settings are for RouteWise staff and technicians only. Portal users and other website users cannot use them.

### 5.5 Know the Rules for Overrides

1. A dispatcher moves a job, and the move breaks a hard rule.
2. RouteWise refuses the move.
3. A RouteWise Manager or a System Manager can click **Do it anyway**.
4. RouteWise saves the move and adds a comment "Dispatcher override of: (rules)" to the Route Plan.

No role can move a started or finished job to another technician.

### 5.6 Know Who Can Open Each Page

| Page | Who |
|---|---|
| `/routewise/setup` | RouteWise Manager, System Manager. A dispatcher who opens it gets "Only a RouteWise Manager can change the setup." |
| `/routewise/dispatch`, `/routewise/insights`, `/routewise/pin` | RouteWise Manager, RouteWise Dispatcher, System Manager |
| `/routewise/tech` | RouteWise Technician |
| `/track/<code>` | Anyone with the link |

A user without a staff role who opens a staff page goes to the technician app.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| Only a RouteWise Manager can change the setup. | The user is a dispatcher. Give the user the role RouteWise Manager. |
| Only RouteWise users can use the map. | The user has no RouteWise role. Give the user a RouteWise role. |
| A dispatcher cannot fix an address pin | An administrator removed the Address rights. Give the rights again in Role Permissions Manager. |
| A dispatcher does not see **Do it anyway** | Only a manager can override. |

## 7. Important Notes

- When you set a **User** on a Technician, RouteWise gives that user the role RouteWise Technician.
- Give a technician a Website User, not a System User. See [Technicians](routewise-technicians.md).
