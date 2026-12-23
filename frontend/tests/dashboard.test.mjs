import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");

test("dashboard routes exist for all required sections", () => {
  const requiredPages = [
    "src/app/page.tsx",
    "src/app/search/page.tsx",
    "src/app/projects/page.tsx",
    "src/app/projects/[regNo]/page.tsx",
    "src/app/promoters/page.tsx",
    "src/app/agents/page.tsx",
    "src/app/documents/page.tsx",
    "src/app/history/page.tsx",
  ];
  for (const rel of requiredPages) {
    assert.ok(fs.existsSync(path.join(root, rel)), `Missing page: ${rel}`);
  }
});

test("API client covers required backend endpoints", () => {
  const apiSrc = fs.readFileSync(path.join(root, "src/lib/api.ts"), "utf-8");
  for (const endpoint of [
    "/api/health",
    "/api/overview",
    "/api/search",
    "/api/jobs",
    "/api/projects",
    "/api/promoters",
    "/api/agents",
    "/api/documents",
    "/cancel",
    "/retry",
    "/verify",
    "/history",
  ]) {
    assert.ok(apiSrc.includes(endpoint), `API client missing endpoint ${endpoint}`);
  }
});
