import type { ReactNode } from "react";
import { language, t } from "./i18n";

/** The mark: two squares make the eight pointed star of zellige. One is the drawing, one the requirement; the check is where
 *  they meet. The same drawing is in docs/brand/reviewpulse-mark.svg and the page's icon. */
export function Logo() {
  return (
    <svg className="logo" viewBox="0 0 32 32" aria-hidden="true">
      <rect className="tile" width="32" height="32" rx="8" />
      <rect className="drawing" x="8.25" y="8.25" width="15.5" height="15.5" />
      <path className="requirement" d="M16 5.04 26.96 16 16 26.96 5.04 16Z" />
      <path className="tick" d="m12 16.3 2.8 2.8 5.4-5.6" />
    </svg>
  );
}

export const Brand = () => <div className="brand"><Logo /><span>ReviewPulse</span></div>;

// one family of line icons, drawn here: 24 by 24, 1.8 stroke
const ICONS = {
  work: "M4 6.5h16M4 12h16M4 17.5h10",
  team: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm-6.5 9c.6-3.4 3.3-5.5 6.5-5.5s5.9 2.1 6.5 5.5M16 4.6a3.5 3.5 0 0 1 0 6.3M18 14.8c1.9.8 3.2 2.600 3.6 5.2",
};
export const Icon = ({ name }: { name: keyof typeof ICONS }) => (
  <svg className="icon" viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[name]} /></svg>
);

export const roleName = (role: string) => {
  const names: Record<string, string> = { admin: t("Administrator"), coordinator: t("Coordinator"), reviewer: t("Reviewer"),
    applicant: t("Applicant") };
  return names[role] ?? role;
};
export const roleNames = (roles: string[]) => roles.map(roleName).join(` ${t("and")} `);

export const Spinner = ({ label }: { label: string }) => (
  <div className="spinner" role="status"><i aria-hidden="true" />{label}</div>
);

export const Problem = ({ text }: { text: string }) => (text ? <p className="problem" role="alert">{text}</p> : null);

export const Field = ({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) => (
  <label className="field"><span>{label}</span>{children}{hint && <small>{hint}</small>}</label>
);

export const when = (iso: string) =>
  iso ? new Date(iso).toLocaleDateString(language() === "fr" ? "fr-MA" : "en-GB",
    { day: "numeric", month: "short", year: "numeric" }) : "";
