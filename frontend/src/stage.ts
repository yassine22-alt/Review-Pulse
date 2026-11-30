import type { Project } from "./api";
import { t } from "./i18n";

export type Lane = "waiting" | "working" | "review";

/** Where a submission stands, read only from what the server reports, and the one thing to do next. */
export function stage(p: Project): { lane: Lane; label: string; next: string } {
  const running = p.active_jobs[0];
  if (running) return { lane: "working", label: t("Reading"), next: running.message || t("The server is reading the files.") };
  if (!p.plan) return { lane: "waiting", label: t("Needs drawings"), next: t("Upload the plan set.") };
  if (!p.requirements) return { lane: "waiting", label: t("Needs requirements"), next: t("Upload the code or checklist.") };
  if (!p.analysed) return { lane: "waiting", label: t("Drawings not read"), next: t("Open it to see what went wrong.") };
  if (!p.checked) return { lane: "review", label: t("Files read"), next: t("Approve the checks on the review desk.") };
  return { lane: "review", label: t("Checked"), next: t("Open it for the correction list.") };
}
