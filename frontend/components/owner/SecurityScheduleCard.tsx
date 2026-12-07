"use client";

import { useEffect, useState } from "react";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import {
  createScheduleException,
  createTrustedWindow,
  deleteScheduleException,
  deleteTrustedWindow,
  getScheduleExceptions,
  getTrustedWindows,
  type SecurityScheduleException,
  type SecurityTrustedWindow,
} from "../../lib/businesses";

const dayNames = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

const inputClassName =
  "mt-1 w-full rounded-md border border-border bg-white px-3 py-2 text-sm text-brand-900";

export function SecurityScheduleCard({ businessId }: { businessId: number }) {
  const [exceptions, setExceptions] = useState<SecurityScheduleException[]>([]);
  const [trustedWindows, setTrustedWindows] = useState<SecurityTrustedWindow[]>([]);
  const [exceptionDate, setExceptionDate] = useState("");
  const [exceptionLabel, setExceptionLabel] = useState("");
  const [trustedDay, setTrustedDay] = useState("1");
  const [trustedLabel, setTrustedLabel] = useState("");
  const [trustedStart, setTrustedStart] = useState("06:00");
  const [trustedEnd, setTrustedEnd] = useState("09:00");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([getScheduleExceptions(businessId), getTrustedWindows(businessId)])
      .then(([loadedExceptions, loadedWindows]) => {
        if (active) {
          setExceptions(loadedExceptions);
          setTrustedWindows(loadedWindows);
        }
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load security schedule.");
        }
      });
    return () => {
      active = false;
    };
  }, [businessId]);

  async function addException() {
    if (!exceptionDate || !exceptionLabel.trim()) {
      setError("Add a date and label for the holiday or exception.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const created = await createScheduleException(businessId, {
        exception_date: exceptionDate,
        label: exceptionLabel.trim(),
        is_closed: true,
        opens_at: null,
        closes_at: null,
        enabled: true,
      });
      setExceptions((current) => [...current, created]);
      setExceptionDate("");
      setExceptionLabel("");
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not save exception.");
    } finally {
      setSaving(false);
    }
  }

  async function addTrustedWindow() {
    if (!trustedLabel.trim() || !trustedStart || !trustedEnd) {
      setError("Add a label and complete trusted-access times.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const created = await createTrustedWindow(businessId, {
        day_of_week: Number(trustedDay),
        exception_date: null,
        label: trustedLabel.trim(),
        starts_at: trustedStart,
        ends_at: trustedEnd,
        enabled: true,
      });
      setTrustedWindows((current) => [...current, created]);
      setTrustedLabel("");
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not save trusted hours.");
    } finally {
      setSaving(false);
    }
  }

  async function removeException(id: number) {
    await deleteScheduleException(businessId, id);
    setExceptions((current) => current.filter((item) => item.id !== id));
  }

  async function removeTrustedWindow(id: number) {
    await deleteTrustedWindow(businessId, id);
    setTrustedWindows((current) => current.filter((item) => item.id !== id));
  }

  return (
    <Card>
      <h2 className="mb-2 text-lg font-semibold">Holidays and trusted access</h2>
      <p className="mb-5 text-sm text-brand-500">
        Closed dates override weekly hours. Trusted windows prevent alerts during
        recurring staff or cleaning access.
      </p>
      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <h3 className="font-medium text-brand-900">Closed dates</h3>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <label className="text-sm text-brand-700">
              Date
              <input className={inputClassName} type="date" value={exceptionDate} onChange={(event) => setExceptionDate(event.target.value)} />
            </label>
            <label className="text-sm text-brand-700">
              Label
              <input className={inputClassName} value={exceptionLabel} onChange={(event) => setExceptionLabel(event.target.value)} placeholder="Public holiday" />
            </label>
          </div>
          <Button type="button" size="sm" className="mt-3" disabled={saving} onClick={addException}>Add closed date</Button>
          <div className="mt-4 space-y-2 text-sm">
            {exceptions.length === 0 ? <p className="text-brand-500">No closed dates configured.</p> : exceptions.map((item) => (
              <div key={item.id} className="flex items-center justify-between rounded-md bg-brand-50 px-3 py-2">
                <span>{item.exception_date} · {item.label}</span>
                <Button type="button" variant="ghost" size="sm" onClick={() => removeException(item.id)}>Remove</Button>
              </div>
            ))}
          </div>
        </div>
        <div>
          <h3 className="font-medium text-brand-900">Staff or cleaning hours</h3>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <label className="text-sm text-brand-700">
              Weekday
              <select className={inputClassName} value={trustedDay} onChange={(event) => setTrustedDay(event.target.value)}>{dayNames.map((name, index) => <option key={name} value={index}>{name}</option>)}</select>
            </label>
            <label className="text-sm text-brand-700">
              Label
              <input className={inputClassName} value={trustedLabel} onChange={(event) => setTrustedLabel(event.target.value)} placeholder="Cleaning team" />
            </label>
            <label className="text-sm text-brand-700">
              Starts
              <input className={inputClassName} type="time" value={trustedStart} onChange={(event) => setTrustedStart(event.target.value)} />
            </label>
            <label className="text-sm text-brand-700">
              Ends
              <input className={inputClassName} type="time" value={trustedEnd} onChange={(event) => setTrustedEnd(event.target.value)} />
            </label>
          </div>
          <Button type="button" size="sm" className="mt-3" disabled={saving} onClick={addTrustedWindow}>Add trusted hours</Button>
          <div className="mt-4 space-y-2 text-sm">
            {trustedWindows.length === 0 ? <p className="text-brand-500">No trusted windows configured.</p> : trustedWindows.map((item) => (
              <div key={item.id} className="flex items-center justify-between rounded-md bg-brand-50 px-3 py-2">
                <span>{dayNames[item.day_of_week ?? 0]} · {item.starts_at.slice(0, 5)}–{item.ends_at.slice(0, 5)} · {item.label}</span>
                <Button type="button" variant="ghost" size="sm" onClick={() => removeTrustedWindow(item.id)}>Remove</Button>
              </div>
            ))}
          </div>
        </div>
      </div>
      {error && <p className="mt-4 text-sm text-red-700" role="alert">{error}</p>}
    </Card>
  );
}
