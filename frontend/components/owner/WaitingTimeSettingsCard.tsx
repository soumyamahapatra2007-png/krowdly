"use client";

import { useEffect, useState } from "react";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import {
  getOperationsProfile,
  saveOperationsProfile,
  type OperationsProfileInput,
} from "../../lib/businesses";

type WaitingTimeSettingsCardProps = {
  businessId: number | null;
  businessName: string | undefined;
  category: string | undefined;
};

type FormState = Record<keyof OperationsProfileInput, string>;

const fields: (keyof OperationsProfileInput)[] = [
  "employees_count",
  "available_employees",
  "service_stations",
  "haircut_duration_minutes",
  "beard_duration_minutes",
  "other_service_duration_minutes",
  "seating_capacity",
  "table_count",
  "dining_duration_minutes",
  "average_table_turnover_per_hour",
  "service_capacity",
  "available_service_capacity",
  "default_service_duration_minutes",
];

const emptyForm = fields.reduce((result, field) => {
  result[field] = "";
  return result;
}, {} as FormState);

const inputClassName =
  "mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground";

function profileType(category: string | undefined) {
  const value = (category ?? "").toLowerCase();
  if (["salon", "barber", "beauty", "spa"].some((item) => value.includes(item))) {
    return "salon";
  }
  if (["restaurant", "cafe", "food", "dining", "bakery"].some((item) => value.includes(item))) {
    return "restaurant";
  }
  return "other";
}

function labelFor(field: keyof OperationsProfileInput) {
  return {
    employees_count: "Total employees / barbers",
    available_employees: "Employees available right now",
    service_stations: "Service stations",
    haircut_duration_minutes: "Average haircut (minutes)",
    beard_duration_minutes: "Average beard trim (minutes)",
    other_service_duration_minutes: "Other service duration (minutes)",
    seating_capacity: "Seating capacity",
    table_count: "Number of tables",
    dining_duration_minutes: "Average dining duration (minutes)",
    average_table_turnover_per_hour: "Average table turnover per hour",
    service_capacity: "Simultaneous service capacity",
    available_service_capacity: "Service capacity available now",
    default_service_duration_minutes: "Default service duration (minutes)",
  }[field];
}

export function WaitingTimeSettingsCard({
  businessId,
  businessName,
  category,
}: WaitingTimeSettingsCardProps) {
  const kind = profileType(category);
  const [form, setForm] = useState<FormState>(emptyForm);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    if (!businessId) {
      return;
    }
    const id = businessId;

    async function loadProfile() {
      setIsLoading(true);
      setError(null);
      try {
        const profile = await getOperationsProfile(id);
        if (!active) return;
        const next = { ...emptyForm };
        if (profile) {
          for (const field of fields) {
            const value = profile[field];
            next[field] = value === null || value === undefined ? "" : String(value);
          }
        }
        setForm(next);
      } catch (loadError: unknown) {
        if (active) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load waiting-time settings."
          );
        }
      } finally {
        if (active) setIsLoading(false);
      }
    }

    void loadProfile();

    return () => {
      active = false;
    };
  }, [businessId]);

  function setField(field: keyof OperationsProfileInput, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!businessId) return;
    setIsSaving(true);
    setError(null);
    setMessage(null);

    const payload = fields.reduce((result, field) => {
      const value = form[field].trim();
      result[field] = value === "" ? null : Number(value);
      return result;
    }, {} as Record<keyof OperationsProfileInput, number | null>);

    try {
      await saveOperationsProfile(businessId, payload);
      setMessage("Waiting-time rules saved. Customer predictions will update from the next request.");
    } catch (saveError: unknown) {
      setError(
        saveError instanceof Error
          ? saveError.message
          : "We could not save waiting-time settings."
      );
    } finally {
      setIsSaving(false);
    }
  }

  const visibleFields =
    kind === "salon"
      ? fields.slice(0, 6)
      : kind === "restaurant"
        ? fields.slice(6, 10)
        : fields.slice(10, 13);

  return (
    <section className="mb-8">
      <Card>
        <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold">Smart waiting-time settings</h2>
            <p className="mt-1 text-sm text-brand-500">
              {businessName
                ? `Configure transparent ${kind} rules for ${businessName}.`
                : "Select a business to configure its category-specific rules."}
            </p>
          </div>
          <span className="rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold capitalize text-brand-700">
            {kind} profile
          </span>
        </div>

        {!businessId ? (
          <p className="text-sm text-brand-500">Register or select a business first.</p>
        ) : isLoading ? (
          <p className="text-sm text-brand-500">Loading waiting-time settings...</p>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {visibleFields.map((field) => (
                <label key={field} className="block text-sm text-brand-700">
                  {labelFor(field)}
                  <input
                    required
                    type="number"
                    min={field === "average_table_turnover_per_hour" ? "0.1" : "1"}
                    step={field === "average_table_turnover_per_hour" ? "0.1" : "1"}
                    value={form[field]}
                    onChange={(event) => setField(field, event.target.value)}
                    className={inputClassName}
                  />
                </label>
              ))}
            </div>

            <p className="rounded-lg border border-border bg-background p-3 text-xs leading-5 text-brand-500">
              Current occupancy comes from published records or the consented AI
              camera. Opening hours and these staffing/service settings are used
              to avoid showing a wait estimate when the business is closed.
            </p>

            {error && <p className="text-sm text-red-700" role="alert">{error}</p>}
            {message && <p className="text-sm text-emerald-700" role="status">{message}</p>}

            <Button type="submit" disabled={isSaving}>
              {isSaving ? "Saving rules..." : "Save waiting-time rules"}
            </Button>
          </form>
        )}
      </Card>
    </section>
  );
}
