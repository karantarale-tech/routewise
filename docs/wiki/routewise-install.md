# Install RouteWise

## 1. Purpose

To define how to install, run, upgrade, back up, and uninstall RouteWise on a Frappe bench.

## 2. Scope

A system administrator does this once per site, and again for each upgrade.

## 3. Before You Start

Make sure the server has these items:

| Item | Requirement |
|---|---|
| Frappe | Version 16 (`frappe>=16,<17`) |
| ERPNext | Version 16, installed on the site |
| Python | 3.14 |
| Node.js and Yarn | For `bench build`. The CI uses Node 24. |
| MariaDB | The version that Frappe 16 supports. The CI uses MariaDB 11.8. |
| Redis | The Redis cache and queue of the bench. RouteWise keeps saved road times in the Redis cache. |
| Scheduler | On. RouteWise has scheduled jobs. See [Automation](routewise-automation.md). |
| Background workers | Running, for the `long`, `short` and `default` queues. A plan run is a background job. |
| Socket.io | Running. The Dispatch screen and the technician app get live updates through it. |
| HTTPS | Necessary for the technician app to work offline and to install on a phone. |
| ortools | Python package `ortools~=9.15`. The app installs it. |

## 4. Open the Page

Use a terminal on the server. Go to the bench folder, for example `cd ~/frappe-bench`.

## 5. Procedure

### 5.1 Install the App

1. Get the app:

   ```
   bench get-app <repository-url> --branch version-16
   ```

2. Install it on the site:

   ```
   bench --site <site> install-app routewise
   ```

3. Build the assets:

   ```
   bench build --app routewise
   ```

`bench get-app` installs the Python packages of the app, which include `ortools`. `bench build` also builds the RouteWise pages in `frontend/`.

### 5.2 What the Install Does

The install does these things one time:

1. It makes the roles **RouteWise Manager**, **RouteWise Dispatcher** and **RouteWise Technician**.
2. It saves **RouteWise Settings** once, so every default value is stored. It sets the default company.
3. It gives RouteWise Manager and RouteWise Dispatcher these rights on ERPNext doctypes:
   - **Address**: read, write, create.
   - **Customer**, **Sales Order**, **Holiday List**, **Employee**: read.
4. It adds the database indexes of RouteWise, and one unique key: one Route Plan for each day and depot.

A `bench migrate` does not give these rights again. If an administrator removes a right, it stays removed.

### 5.3 Open RouteWise for the First Time

1. Log in as a System Manager or a RouteWise Manager.
2. Open `/routewise`. A manager goes to the guided setup.
3. Do the steps. See [Guided Setup](routewise-guided-setup.md).

### 5.4 Set Up a Production Server

1. Set up nginx and supervisor:

   ```
   sudo bench setup production <user>
   ```

2. Set up HTTPS for the site address, for example with Let's Encrypt:

   ```
   sudo bench setup lets-encrypt <site>
   ```

3. Turn the scheduler on:

   ```
   bench --site <site> enable-scheduler
   ```

4. Make sure that supervisor runs workers for the `long`, `short` and `default` queues. `bench setup production` adds them.
5. Make sure that supervisor runs the socket.io process. nginx sends `/socket.io` to it. RouteWise connects to socket.io on the same address as the page, so any port in nginx works.
6. Make sure that the outgoing email account works. RouteWise sends route emails to technicians, and visit updates to customers when they are on.

RouteWise uses these queues:

| Queue | RouteWise jobs |
|---|---|
| `long` | Plan day, Re-plan, Fill gaps, Plan several days, Compare plans |
| `short` | Map pin lookups, Redraw roads, customer text messages |
| `default` | Frappe jobs, such as email |

### 5.5 Upgrade

1. Take a backup:

   ```
   bench --site <site> backup
   ```

2. Get the new code and run the migration:

   ```
   bench update
   ```

   `bench update` pulls every app, runs the migration and builds the assets. To do the steps for RouteWise only, use `git pull` in `apps/routewise`, then `bench --site <site> migrate`, then `bench build --app routewise`.
3. Restart the bench:

   ```
   bench restart
   ```

4. Tell the technicians to reload the app on the phone. The app gets the new version on the next load.

### 5.6 Back Up

1. Use the normal site backup: `bench --site <site> backup --with-files`.
2. Include private files. Photos and signatures are private files on the Service Job.

The saved road times are only in the Redis cache. They are not in the backup. After a restore, RouteWise asks the road service again and saves the answers again. The first plan after a restore can take longer, and it uses more requests of a paid road service.

### 5.7 Uninstall

1. Take a backup.
2. Uninstall the app:

   ```
   bench --site <site> uninstall-app routewise
   ```

Before the uninstall, RouteWise does these things:

- It removes the RouteWise roles from the permission rules of Address, Customer, Sales Order, Holiday List and Employee.
- If the custom permission copy of such a doctype is the same as the ERPNext rules, it removes the copy. The doctype then uses the ERPNext rules again. A copy that an administrator changed stays.

These items stay after the uninstall:

- The three roles RouteWise Manager, RouteWise Dispatcher and RouteWise Technician.
- The RouteWise keys in the Redis cache. Each key has an expiry time and goes away by itself.

## 6. Troubleshooting

| Message or problem | Cause and fix |
|---|---|
| A plan stays at the progress bar and does not end | No worker runs the `long` queue. Start the workers with `bench start` or supervisor. |
| **Live updates paused** on the Dispatch map | The socket.io process does not run, or nginx does not send `/socket.io` to it. Start it, and check the nginx configuration. |
| The technician app does not work offline | The site uses HTTP. Set up HTTPS. |
| No map pins are found, and Auto-plan does not run | The scheduler is off. Run `bench --site <site> enable-scheduler`. |
| A self-hosted Valhalla server does not start on port 8002 | A second bench uses port 8002. Map Valhalla to another port. See [Roads and Maps](routewise-roads-and-maps.md). |

## 7. Important Notes

- Do not run the RouteWise tests on a site with real data. See the developer testing guide in the repository.
- RouteWise needs no `site_config.json` keys.
- RouteWise adds no worker queue. It uses the standard queues.
