import { useEffect, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import { Field } from "../ui";

export interface Details { occupancy: string; location: string; base_pack: string }
interface Pack { name: string; rules: number; docs: string[] }

const uses = () => [t("Residential, one or two homes"), t("Residential, apartment building"), t("Office"), t("Retail"),
  t("School or childcare"), t("Health care"), t("Assembly"), t("Industrial"), t("Storage"), t("Mixed use")];

/** The building and the rule set of a submission. The use and the place are recorded and head the correction list; they
 *  choose no rule. The checks come from the uploaded document unless a rule set is added here. */
export function AboutFields({ value, onChange }: { value: Details; onChange: (v: Details) => void }) {
  const [packs, setPacks] = useState<Pack[]>([]);
  useEffect(() => { api<Pack[]>("/api/packs").then(setPacks).catch(() => setPacks([])); }, []);
  return (
    <>
      <Field label={t("Building use")} hint={t("In your office's words. It is recorded; it does not choose rules.")}>
        <input list="building-uses" maxLength={160} value={value.occupancy}
          onChange={(e) => onChange({ ...value, occupancy: e.target.value })} />
      </Field>
      <datalist id="building-uses">{uses().map((u) => <option key={u} value={u} />)}</datalist>
      <Field label={t("Location")} hint={t("Town, district or jurisdiction.")}>
        <input maxLength={160} value={value.location} onChange={(e) => onChange({ ...value, location: e.target.value })} />
      </Field>
      <Field label={t("Rule set added to your document")}>
        <select value={value.base_pack} onChange={(e) => onChange({ ...value, base_pack: e.target.value })}>
          <option value="">{t("None, only your document")}</option>
          {packs.map((p) => (
            <option key={p.name} value={p.name}>{t("{name}: {n} example rules, not your local code", { name: p.name, n: p.rules })}</option>
          ))}
        </select>
      </Field>
    </>
  );
}
