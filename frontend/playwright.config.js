// Copyright (c) 2026, Karan and contributors
// For license information, please see license.txt

import { defineConfig } from "@playwright/test";

// Needs a site with RouteWise installed and two users: a RouteWise Manager and a RouteWise Technician.
//   RW_E2E_URL        site address (default http://localhost:8000)
//   RW_E2E_RESOLVE    optional "host=ip" for sites that only resolve locally, e.g. mysite.local=127.0.0.1
//   RW_E2E_MANAGER    manager login        RW_E2E_TECH   technician login        RW_E2E_PASSWORD   their password
const resolve = process.env.RW_E2E_RESOLVE;

export default defineConfig({
	testDir: "./e2e",
	timeout: 90_000,
	workers: 1, // the tests share one demo plan
	retries: 0,
	use: {
		baseURL: process.env.RW_E2E_URL || "http://localhost:8000",
		viewport: { width: 1500, height: 900 },
		launchOptions: resolve
			? { args: [`--host-resolver-rules=MAP ${resolve.replace("=", " ")}`] }
			: {},
		screenshot: "only-on-failure",
	},
});
