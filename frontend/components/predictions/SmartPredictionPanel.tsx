import { Card } from "../ui/card";
import type { SmartPredictionResponse } from "../../lib/businesses";

function hourLabel(hour: number) {
  return `${String(hour).padStart(2, "0")}:00`;
}

function qualityClass(quality: SmartPredictionResponse["data_quality"]) {
  return quality === "high"
    ? "bg-emerald-50 text-emerald-700"
    : quality === "medium"
      ? "bg-amber-50 text-amber-700"
      : "bg-slate-100 text-slate-600";
}

export function SmartPredictionPanel({
  predictions,
}: {
  predictions: SmartPredictionResponse | null;
}) {
  if (!predictions) {
    return null;
  }

  if (!predictions.available) {
    return (
      <Card>
        <h2 className="mb-2 text-lg font-semibold">Smart waiting estimate</h2>
        <p className="text-sm text-brand-500">{predictions.message}</p>
      </Card>
    );
  }

  return (
    <Card>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">Smart waiting estimate</h2>
          <p className="mt-1 text-xs text-brand-500">
            Transparent {predictions.category_type} rules · no trained ML model
          </p>
        </div>
        <span
          className={`rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${qualityClass(
            predictions.data_quality
          )}`}
        >
          {predictions.data_quality} data · {predictions.confidence_percent}% confidence
        </span>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3 md:grid-cols-4">
        <div className="rounded-xl bg-brand-50 p-3">
          <p className="text-2xl font-bold text-brand-800">
            {predictions.estimated_wait_minutes ?? "—"}
            {predictions.estimated_wait_minutes !== null && " min"}
          </p>
          <p className="text-xs text-brand-500">Estimated current wait</p>
        </div>
        <div className="rounded-xl bg-brand-50 p-3">
          <p className="text-2xl font-bold text-brand-800">
            {predictions.current_occupancy_percent ?? "—"}%
          </p>
          <p className="text-xs text-brand-500">Current occupancy</p>
        </div>
        <div className="rounded-xl bg-brand-50 p-3">
          <p className="text-2xl font-bold text-brand-800">
            {predictions.is_open_now ? "Open" : "Closed"}
          </p>
          <p className="text-xs text-brand-500">Operating status</p>
        </div>
        <div className="rounded-xl bg-brand-50 p-3">
          <p className="text-2xl font-bold text-brand-800">
            {predictions.recommended_times.length}
          </p>
          <p className="text-xs text-brand-500">Recommended windows</p>
        </div>
      </div>

      <p className="mt-4 rounded-lg border border-border bg-background p-3 text-xs leading-5 text-brand-600">
        How this is calculated: {predictions.wait_method}.
      </p>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div>
          <h3 className="mb-2 text-sm font-semibold text-brand-800">
            Next few hours
          </h3>
          <div className="grid grid-cols-2 gap-2">
            {predictions.next_hours.map((window) => (
              <div
                key={`${window.start_hour}-${window.data_source}`}
                className="rounded-lg border border-border p-2 text-xs"
              >
                <div className="flex justify-between gap-2 font-semibold text-brand-700">
                  <span>{hourLabel(window.start_hour)}</span>
                  <span>{window.is_open ? `${window.average_occupancy_percent}%` : "Closed"}</span>
                </div>
                <p className="mt-1 text-brand-500">
                  {window.is_open ? window.crowd_level : "Outside opening hours"}
                </p>
              </div>
            ))}
          </div>
        </div>

        <div>
          <h3 className="mb-2 text-sm font-semibold text-brand-800">
            Recommended visiting times
          </h3>
          {predictions.recommended_times.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {predictions.recommended_times.map((window) => (
                <span
                  key={`recommended-${window.start_hour}`}
                  className="rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-700"
                >
                  {hourLabel(window.start_hour)} · {window.average_occupancy_percent}% average
                </span>
              ))}
            </div>
          ) : (
            <p className="text-xs text-brand-500">Not enough history yet.</p>
          )}

          <h3 className="mb-2 mt-5 text-sm font-semibold text-brand-800">
            Historical peak / quiet hours
          </h3>
          <div className="flex flex-wrap gap-2 text-xs">
            {predictions.historical_peak_hours.slice(0, 3).map((window) => (
              <span
                key={`peak-${window.start_hour}`}
                className="rounded-full bg-red-50 px-3 py-1.5 text-red-700"
              >
                Peak {hourLabel(window.start_hour)} · {window.average_occupancy_percent}%
              </span>
            ))}
            {predictions.historical_quiet_hours.slice(0, 3).map((window) => (
              <span
                key={`quiet-${window.start_hour}`}
                className="rounded-full bg-blue-50 px-3 py-1.5 text-blue-700"
              >
                Quiet {hourLabel(window.start_hour)} · {window.average_occupancy_percent}%
              </span>
            ))}
          </div>
        </div>
      </div>

      <p className="mt-5 text-xs leading-5 text-brand-500">{predictions.message}</p>
    </Card>
  );
}
