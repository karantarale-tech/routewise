# Copyright (c) 2026, Karan and contributors
# For license information, please see license.txt

"""Turn the five sliders into integer solver costs. All costs are 'seconds of driving'."""

from routewise.planning.model import DAY, PRIORITY_FACTOR, Weights

PRESETS = {
	"Balanced": Weights(5, 5, 5, 3, 3),
	"Least driving": Weights(10, 4, 5, 1, 2),
	"Important jobs first": Weights(4, 10, 3, 3, 3),
	"Fair workload": Weights(5, 5, 6, 10, 3),
}

DROP_BASE = 2 * 3600  # one priority step is worth about two hours of driving
PREFERRED_COST = 600  # 10 min of driving per weight unit
DAY_DELAY = 4 * 3600  # one day of waiting costs about 4 hours of driving, times the priority factor


def preset(name):
	return PRESETS.get(name, PRESETS["Balanced"])


def clamp(weights):
	"""Keep every slider in 0..10 so costs cannot overflow."""
	return Weights(*(min(10, max(0, float(v))) for v in vars(weights).values()))


def drive_cost(w, seconds):
	return int(w.driving * seconds)


def priority_factor(job):
	return min(PRIORITY_FACTOR.get(job.priority + job.due_boost, 50), PRIORITY_FACTOR[4])


def day_cost(job, day):
	"""Why a job goes on the first possible day: later days cost more, urgent jobs most."""
	return day * DAY_DELAY * priority_factor(job)


def drop_penalty(w, job):
	factor = priority_factor(job)
	if job.locked_to:
		factor = PRIORITY_FACTOR[4] * 10
	return int(max(w.important, 1) * factor * DROP_BASE)


def preferred_cost(w):
	return int(w.preferred * PREFERRED_COST)


def overtime_coefficient(w):
	return int(w.overtime * 2)


def fair_end(shift_start, total_service, n_techs):
	"""Average service time per technician. Travel adds the same slope to everyone, so
	penalising time past this average still pushes work toward an even split."""
	return min(DAY, shift_start + int(total_service / max(n_techs, 1)))
