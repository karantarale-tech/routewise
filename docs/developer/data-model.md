# Data model

All DocTypes are in module **RouteWise**. ERPNext DocTypes that RouteWise reads: Company, Customer, Address, Sales Order (with Sales Order Item), Holiday List, Employee. HRMS Leave Application is read only when the leave reader is on and HRMS is installed.

## Master data

| DocType | Naming | Key fields |
|---|---|---|
| Depot | `depot_name` | `company`, `holiday_list`, `address`, `latitude`, `longitude`, `pin_status`. |
| Technician | `technician_name` | `active`, `depot`, `user`, `employee`, `color`, `skills` (Technician Skill), `vehicle_type`, `max_jobs_per_day`, `start_from` / `end_at` (Depot or Home), `home_address`, `home_latitude`, `home_longitude`, `custom_hours` with `work_start`, `work_end`, `break_minutes`, `break_after`, `break_before`, `max_overtime_min`, `holiday_list`. |
| Service Skill | `skill_name` | `description` |
| Service Job Type | `job_type_name` | `default_duration_min`, `vehicle_type`, `color`, `skills` (Service Job Type Skill) |
| Vehicle Type | `vehicle_type_name` | `road_profile` (Car or Truck), `speed_factor`, `height_m`, `weight_t` |
| Unavailability | `UNAV-.YYYY.-` | `technician`, `reason`, `from_datetime`, `to_datetime`, `source` (Manual, HRMS, Plan), `source_name` |

## Jobs

**Service Job** (`SJ-.YYYY.-`):

| Group | Fields |
|---|---|
| What and where | `customer`, `job_type`, `address`, `contact_phone`, `latitude`, `longitude`, `description`, `company`, `depot` |
| When | `job_date`, `due_date`, `window_from`, `window_to`, `duration_min` |
| Rules | `priority` (Low, Normal, High, Urgent), `skills` (Service Job Skill), `vehicle_type`, `preferred_technician` |
| Plan result | `status`, `route_plan`, `technician`, `planned_start`, `planned_end`, `locked` |
| Actuals | `actual_start`, `actual_end`, `notes` |
| Source | `source_doctype`, `source_name`, `source_row` (hidden) |
| Customer | `contact_email`, `tracking_token` (hidden, made on first use), `notified_window` (hidden: the window the customer was last told) |
| Proof | `signature`, `signed_by`. Photos are private File records named `photo-{job}-{key}`. |

Status values: Open, Planned, Scheduled, On the way, In progress, Done, Could not do, Cancelled. `collect.PLANNABLE` = Open, Planned, Scheduled. `collect.STARTED` = On the way, In progress, Done, Could not do.

## Plans and routes

**Route Plan** (`RP-{plan_date}-{##}`). One per depot and day, enforced by a unique index on (`plan_date`, `depot`) and by `validate`.

| Group | Fields |
|---|---|
| Identity | `plan_date`, `depot`, `company` (hidden) |
| State | `status` (Draft, Planning, Planned, Failed, Published), `road_source` (Roads, Times only, Partly estimated), `last_error`, `revision`, `snapshot_cursor` |
| Style | `planning_style`, `time_limit_sec`, `w_driving`, `w_important`, `w_overtime`, `w_even`, `w_preferred` |
| Totals | `jobs_total`, `jobs_planned`, `jobs_not_planned`, `drive_min`, `drive_km`, `overtime_min`, `utilization_pct` |
| Tables | `technicians` (Route Plan Technician: `technician`, `include`, `work_start`, `work_end`, `note`), `not_planned` (Route Plan Not Planned: `service_job`, `reason`, `detail`, `hint_technician`, `hint_position`, `hint_extra_min`) |

`before_insert` copies the style, weights, and time limit from Settings. `after_insert` adds every active technician of the depot. `on_trash` deletes the plan's routes and snapshots. It sets its Planned and Scheduled jobs back to Open. Started and finished jobs keep their technician and times.

**Technician Route** (`{route_plan}-{technician}`):

| Group | Fields |
|---|---|
| Identity | `route_plan`, `technician`, `plan_date`, `user`, `color`, `profile` |
| State | `status` (Planned, Published, Done), `changed_after_publish`, `acknowledged_on` |
| Totals | `job_count`, `start_time`, `end_time`, `shift_end`, `drive_min`, `drive_km`, `work_min`, `overtime_min` |
| Tables | `stops` (Technician Route Stop) |

**Technician Route Stop**: `seq`, `stop_type` (Start, Job, Break, End), `service_job`, `latitude`, `longitude`, `arrive`, `start`, `finish`, `wait_min`, `leg_drive_min`, `leg_km`, `leg_shape` (polyline6), `leg_steps` (JSON maneuvers), `locked`, `warnings`, and the technician's progress: `done_status`, `actual_arrive`, `actual_finish`, `late_min`, `note`.

**Route Plan Snapshot** (hash): `route_plan`, `revision`, `action`, `summary`, `data`. `data` is JSON: `{"routes": {tech: [[job, locked], …]}, "not_planned": [[job, reason, detail], …]}`.

## Settings

**RouteWise Settings** (Single). Groups:

| Group | Fields |
|---|---|
| General | `company`, `default_depot`, `default_job_type`, `country_code`, `units`, `time_format` |
| Roads | `road_engine` (OpenRouteService, Valhalla, OSRM, Google Maps, Estimates only), `ors_api_key`, `engine_url`, `google_api_key`, `google_monthly_limit`, `google_draw_routes`, `max_matrix_pairs` (0 = automatic), `request_timeout_sec`, `road_data_version` |
| Road health | `roads_ok`, `roads_checked_on`, `roads_message`, `average_speed_kmh`, `road_factor`, `estimate_learned_on` |
| Map | `map_provider`, `map_style`, `dark_map_style`, `tile_style_url_override`, `google_map_type`, `google_maps_browser_key`, `google_tiles_monthly_limit`, `google_logo_url` |
| Address search | `geocoder` (Automatic, OpenRouteService, Photon, Nominatim), `geocoder_url_override` |
| Working day | `work_start`, `work_end`, `max_overtime_min`, `break_minutes`, `break_after`, `break_before`, `default_holiday_list` |
| Planning | `planning_style`, `time_limit_sec` (0 = automatic), the five weights |
| Traffic | `traffic_mode`, `traffic_weekdays_only`, `traffic_api_key`, `traffic_step_min`, `traffic_updated_on`, `traffic_periods` (RouteWise Traffic Period: `start_time`, `end_time`, `factor`, `source`) |
| Automation | `auto_plan`, `auto_plan_time`, `auto_publish`, `read_hrms_leave` |
| Customers | `notify_customers`, `eta_window_min` (0 on an old site means 60), `notify_done`, `notify_sms` |
| Hidden | `setup_complete`, `setup_step` |

A Single DocType stores no defaults until it is saved once. `install.ensure_settings` saves it on install and migrate, when `road_engine` is still empty. Never read a Settings field and assume its JSON default.

## Custom Fields on ERPNext DocTypes

Shipped as fixtures in `routewise/fixtures/custom_field.json`, with `module = RouteWise` and the `rw_` prefix.

| DocType | Fields |
|---|---|
| Address | `rw_section`, `rw_latitude`, `rw_longitude`, `rw_pin_col`, `rw_pin_status` (Not set, Found, Manual, Not found, Off-road). RouteWise sets Not set, Found, Manual and Not found. Off-road is not used yet. A geocoder outage leaves Not set, so `find_missing_pins` tries again., `rw_pin_note` |
| Sales Order Item | `rw_service_job` (Link to Service Job) |

Do not add a Custom Field to another core DocType without agreement.

## Indexes

`install.ensure_indexes` runs at install and after every migrate, so a migrate never loses an index:

| DocType | Index |
|---|---|
| Service Job | (`job_date`, `status`), (`route_plan`), (`status`), (`address`), (`source_doctype`, `source_name`) |
| Technician Route | (`route_plan`, `technician`), (`technician`, `plan_date`, `status`), (`user`) |
| Technician Route Stop | (`service_job`) |
| Route Plan Snapshot | (`route_plan`, `creation`) |
| Unavailability | (`technician`, `from_datetime`) |
| Route Plan | unique (`plan_date`, `depot`) |

## Planner dataclasses

`planning/model.py` holds the pure data the planner uses.

| Class | Fields |
|---|---|
| `Technician` | `id`, `start_loc`, `end_loc`, `shift_start`, `shift_end`, `max_overtime`, `skills`, `vehicle_type`, `profile`, `speed_factor`, `max_jobs`, `break_rule`, `day`, `person` |
| `Job` | `id`, `loc`, `duration`, `priority`, `window`, `skills`, `vehicle_type`, `preferred`, `locked_to`, `due_boost`, `allowed`, `days` |
| `BreakRule` | `earliest`, `latest`, `duration` |
| `Weights` | `driving`, `important`, `overtime`, `even`, `preferred` |
| `Problem` | `techs`, `jobs`, `matrices` ({profile: (seconds, metres)}), `weights`, `time_limit`, `initial_routes`, `locked_order`, `traffic` |
| `Stop` | `kind`, `job_id`, `loc`, `arrive`, `start`, `finish`, `wait`, `drive`, `metres`, `locked`, `warnings` |
| `Route` | `tech_id`, `day`, `stops`, `drive`, `metres`, `work`, `overtime` |
| `NotPlanned` | `job_id`, `reason`, `detail`, `hint_tech`, `hint_position`, `hint_extra` |
| `Solution` | `routes`, `not_planned`, `objective` |

`day` and `person` on `Technician`, `days` on `Job`, and `day` on `Route` serve Plan week. Their defaults keep single-day planning unchanged.
