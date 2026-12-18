// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { createRouter, createWebHistory } from "vue-router";
import { boot } from "./lib/boot";

const routes = [
	{
		path: "/",
		redirect: () =>
			boot.isTechnician && !boot.isStaff
				? "/tech"
				: boot.isManager && !boot.setupComplete
				? "/setup"
				: "/dispatch",
	},
	{
		path: "/setup/:step?",
		name: "Setup",
		component: () => import("@/pages/setup/SetupLayout.vue"),
		meta: { staff: true },
	},
	{
		path: "/dispatch",
		name: "Dispatch",
		component: () => import("@/pages/dispatch/Dispatch.vue"),
		meta: { staff: true },
	},
	{
		path: "/insights",
		name: "Insights",
		component: () => import("@/pages/insights/Insights.vue"),
		meta: { staff: true },
	},
	{
		path: "/pin",
		name: "Pin",
		component: () => import("@/pages/PinPage.vue"),
		meta: { staff: true },
	},
	{ path: "/tech", name: "Tech", component: () => import("@/pages/tech/TechToday.vue") },
	{
		path: "/tech/stop/:seq",
		name: "TechStop",
		component: () => import("@/pages/tech/TechStop.vue"),
		props: true,
	},
	{
		path: "/tech/directions/:seq",
		name: "TechDirections",
		component: () => import("@/pages/tech/TechDirections.vue"),
		props: true,
	},
	{ path: "/:pathMatch(.*)*", redirect: "/" },
];

const router = createRouter({ history: createWebHistory("/routewise"), routes });

router.beforeEach((to) => {
	if (to.meta.staff && !boot.isStaff) return "/tech";
});

export default router;
