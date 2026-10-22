# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Hard-rule checks on a timed route. Used after the solver and for every edit."""

from dataclasses import dataclass

PLAIN = {
	"SKILL_MISMATCH": "the skills do not match",
	"VEHICLE_TYPE_MISMATCH": "the vehicle type does not match",
	"NOT_ALLOWED": "the technician is not allowed",
	"WINDOW_VIOLATION": "the time window cannot be met",
	"SHIFT_LIMIT": "the working day is full",
	"MAX_JOBS": "the job limit for the day is reached",
}

BLOCKING = "blocking"
WARNING = "warning"


@dataclass
class Violation:
	code: str
	severity: str
	job_id: str = ""
	detail: str = ""


def check_route(problem, route):
	tech = problem.tech(route.tech_id)
	found = []
	jobs = [problem.job(j) for j in route.job_ids]
	found += _job_rules(tech, jobs)
	found += _time_rules(problem, tech, route)
	if tech.max_jobs and len(jobs) > tech.max_jobs:
		found.append(Violation("MAX_JOBS", BLOCKING, detail=f"{len(jobs)} > {tech.max_jobs}"))
	return found


def _job_rules(tech, jobs):
	out = []
	for job in jobs:
		if not job.skills <= tech.skills:
			out.append(Violation("SKILL_MISMATCH", BLOCKING, job.id))
		if job.vehicle_type and job.vehicle_type != tech.vehicle_type:
			out.append(Violation("VEHICLE_TYPE_MISMATCH", BLOCKING, job.id))
		if job.allowed is not None and tech.id not in job.allowed:
			out.append(Violation("NOT_ALLOWED", BLOCKING, job.id))
		if job.preferred and job.preferred != tech.person:
			out.append(Violation("NOT_PREFERRED_TECH", WARNING, job.id))
	return out


def _time_rules(problem, tech, route):
	out = []
	for stop in route.stops:
		if stop.kind == "job" and "WINDOW_MISSED" in stop.warnings:
			out.append(Violation("WINDOW_VIOLATION", BLOCKING, stop.job_id))
	end = route.stops[-1].arrive
	if end > tech.shift_end + tech.max_overtime:
		out.append(Violation("SHIFT_LIMIT", BLOCKING, detail=f"ends {end}"))
	elif end > tech.shift_end:
		out.append(Violation("OVERTIME", WARNING, detail=f"{end - tech.shift_end}s"))
	return out


def blocking(violations):
	return [v for v in violations if v.severity == BLOCKING]
