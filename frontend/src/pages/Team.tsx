import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api, type Member, type Role, type User } from "../api";
import { t } from "../i18n";
import { Field, Problem, Spinner, roleName, roleNames } from "../ui";

const ROLES: Role[] = ["reviewer", "coordinator", "admin", "applicant"];
const can = (role: Role): string => ({
  reviewer: t("Approves checks, decides findings and signs off."),
  coordinator: t("Opens submissions and uploads files. Cannot decide findings."),
  admin: t("Manages the team."),
  applicant: t("Outside the office. Sees no submissions yet."),
}[role]);

export function Team({ me }: { me: User }) {
  const [members, setMembers] = useState<Member[] | null>(null);
  const [problem, setProblem] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<Role>("reviewer");
  const [link, setLink] = useState("");
  const [copied, setCopied] = useState(false);

  const load = useCallback(() => api<Member[]>("/api/admin/members").then(setMembers)
    .catch((e: Error) => setProblem(e.message)), []);
  useEffect(() => { load(); }, [load]);

  async function invite(e: FormEvent) {
    e.preventDefault();
    setProblem("");
    setLink("");
    setCopied(false);
    try {
      const out = await api<{ token: string }>("/api/admin/invitations", { method: "POST", json: { email, roles: [role] } });
      setLink(`${window.location.origin}${window.location.pathname}#/join/${out.token}`);
      setEmail("");
    } catch (err) { setProblem((err as Error).message); }
  }

  async function setActive(m: Member, active: boolean) {
    if (!active && !window.confirm(t("Turn off the account of {name}? They are signed out at once.", { name: m.name }))) return;
    try {
      await api(`/api/admin/members/${m.id}`, { method: "PATCH", json: { active } });
      await load();
    } catch (err) { setProblem((err as Error).message); }
  }

  return (
    <>
      <header className="pagehead"><div><h1>{t("Team")}</h1>
        <p className="muted">{t("Who can work in {organisation}.", { organisation: me.organisation })}</p></div></header>
      <form className="card inline" onSubmit={invite}>
        <Field label={t("Email")}>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label={t("Role")} hint={can(role)}>
          <select value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {ROLES.map((r) => <option key={r} value={r}>{roleName(r)}</option>)}
          </select>
        </Field>
        <button className="primary">{t("Create invitation")}</button>
      </form>
      {link && (
        <div className="card notice">
          <strong>{t("Send this link to them yourself.")}</strong>
          <p className="muted small">{t("It works once, for 7 days. It is shown only now.")}</p>
          <code>{link}</code>
          <button onClick={() => navigator.clipboard?.writeText(link).then(() => setCopied(true))}>
            {copied ? t("Copied") : t("Copy link")}
          </button>
        </div>
      )}
      <Problem text={problem} />
      {!members ? <Spinner label={t("Loading the team")} /> : (
        <table className="card">
          <thead><tr><th>{t("Name")}</th><th>{t("Email")}</th><th>{t("Role")}</th><th><span className="sr">{t("Account")}</span></th></tr></thead>
          <tbody>
            {members.map((m) => (
              <tr key={m.id} className={m.active ? "" : "off"}>
                <td>{m.name}{m.id === me.id && ` (${t("you")})`}</td>
                <td>{m.email}</td>
                <td>{roleNames(m.roles)}</td>
                <td>{m.id !== me.id && (
                  <button className="link" onClick={() => setActive(m, !m.active)}>{m.active ? t("Turn off") : t("Turn on")}</button>
                )}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
