"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { Header } from "../../../components/layout/header";
import { Footer } from "../../../components/layout/footer";
import { Card } from "../../../components/ui/card";
import { SmartPredictionPanel } from "../../../components/predictions/SmartPredictionPanel";
import {
  getBusiness,
  getBusinessHours,
  getBusinessServices,
  getLatestOccupancy,
  getSmartPredictions,
  type BackendBusiness,
  type BusinessHours,
  type BusinessService,
  type OccupancyRecord,
  type SmartPredictionResponse,
} from "../../../lib/businesses";

const dayNames = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

export default function BusinessDetails() {
  const params = useParams<{ id: string }>();
  const businessId = Number(params.id);
  const invalidBusinessId = !Number.isInteger(businessId) || businessId <= 0;
  const [business, setBusiness] = useState<BackendBusiness | null>(null);
  const [services, setServices] = useState<BusinessService[]>([]);
  const [hours, setHours] = useState<BusinessHours[]>([]);
  const [occupancy, setOccupancy] = useState<OccupancyRecord | null>(null);
  const [predictions, setPredictions] =
    useState<SmartPredictionResponse | null>(null);
  const [isLoading, setIsLoading] = useState(!invalidBusinessId);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  useEffect(() => {
    if (invalidBusinessId) {
      return;
    }

    let isActive = true;

    async function loadBusinessDetails() {
      try {
        const [
          businessResponse,
          servicesResponse,
          hoursResponse,
          occupancyResponse,
          predictionsResponse,
        ] = await Promise.all([
          getBusiness(businessId),
          getBusinessServices(businessId),
          getBusinessHours(businessId),
          getLatestOccupancy(businessId),
          getSmartPredictions(businessId),
        ]);

        if (isActive) {
          setBusiness(businessResponse);
          setServices(servicesResponse);
          setHours(hoursResponse);
          setOccupancy(occupancyResponse);
          setPredictions(predictionsResponse);
        }
      } catch (error: unknown) {
        if (isActive) {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : "We could not load this business."
          );
        }
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      }
    }

    void loadBusinessDetails();

    return () => {
      isActive = false;
    };
  }, [businessId, invalidBusinessId]);

  const isDevelopmentSample =
    business?.name.startsWith("Sample ·") || business?.name.includes("Demo")
      ? true
      : false;

  return (
    <div className="min-h-screen bg-brand-50">
      <Header title={business?.name ?? "Business details"} />

      <main className="mx-auto max-w-5xl px-4 py-12">
        <Link
          href="/dashboard"
          className="mb-6 inline-block text-sm text-brand-600 hover:text-brand-800"
        >
          ← Back to nearby businesses
        </Link>

        {isLoading && (
          <Card>
            <p className="text-sm text-brand-500">Loading business details...</p>
          </Card>
        )}

        {(errorMessage || invalidBusinessId) && !isLoading && (
          <Card>
            <p className="text-sm text-red-700" role="alert">
              {errorMessage ?? "This business could not be found."}
            </p>
          </Card>
        )}

        {business && !isLoading && (
          <>
            <section className="mb-8 grid grid-cols-1 gap-6 md:grid-cols-2">
              <Card>
                <h1 className="text-3xl font-bold text-brand-800">
                  {business.name}
                </h1>
                <p className="mt-2 text-sm text-brand-600">
                  {business.category}
                </p>
                {isDevelopmentSample && (
                  <p className="mt-4 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-800">
                    Development sample for Bhubaneswar testing. Occupancy,
                    prices, and services are illustrative, not real-time.
                  </p>
                )}
                <p className="mt-4 text-sm text-brand-500">
                  {business.address}
                </p>
                {business.phone && (
                  <p className="mt-2 text-sm text-brand-500">
                    Phone: {business.phone}
                  </p>
                )}
                {business.description && (
                  <p className="mt-4 text-sm text-brand-600">
                    {business.description}
                  </p>
                )}
              </Card>

              <Card>
                <h2 className="mb-4 text-lg font-semibold">
                  Current crowd status
                </h2>
                {occupancy ? (
                  <div className="grid grid-cols-2 gap-4 text-center">
                    <div>
                      <p className="text-2xl font-bold text-brand-800">
                        {occupancy.people_count}
                      </p>
                      <p className="text-xs text-brand-500">People present</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-800">
                        {occupancy.capacity}
                      </p>
                      <p className="text-xs text-brand-500">Capacity</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-800">
                        {Math.round(
                          (occupancy.people_count / occupancy.capacity) * 100
                        )}
                        %
                      </p>
                      <p className="text-xs text-brand-500">
                        Estimated occupancy
                      </p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-600">
                        {occupancy.crowd_level}
                      </p>
                      <p className="text-xs text-brand-500">Crowd level</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-600">
                        {occupancy.source === "ai_video"
                          ? "—"
                          : occupancy.estimated_wait_minutes + " min"}
                      </p>
                      <p className="text-xs text-brand-500">
                        {occupancy.source === "ai_video"
                          ? "Wait not estimated by AI"
                          : "Estimated wait"}
                      </p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-600">
                        {occupancy.source === "ai_video"
                          ? Math.round(occupancy.confidence_score * 100) + "%"
                          : "—"}
                      </p>
                      <p className="text-xs text-brand-500">
                        {occupancy.source === "ai_video"
                          ? "AI confidence"
                          : "Confidence not available"}
                      </p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-brand-600">
                        {occupancy.source === "ai_video"
                          ? occupancy.camera_health
                          : "Manual"}
                      </p>
                      <p className="text-xs text-brand-500">
                        {occupancy.source === "ai_video"
                          ? "Camera health"
                          : "Update source"}
                      </p>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-brand-500">
                    Current crowd and waiting-time data is not available yet.
                  </p>
                )}
              </Card>
            </section>

            <section className="mb-8 grid grid-cols-1 gap-6 md:grid-cols-2">
              <Card>
                <h2 className="mb-4 text-lg font-semibold">
                  Services and prices
                </h2>
                {services.length > 0 ? (
                  <div className="space-y-3">
                    {services.map((service) => (
                      <div
                        key={service.id}
                        className="flex items-start justify-between gap-4 border-b border-border pb-3 last:border-0 last:pb-0"
                      >
                        <div>
                          <p className="font-medium text-brand-800">
                            {service.name}
                          </p>
                          {service.description && (
                            <p className="mt-1 text-xs text-brand-500">
                              {service.description}
                            </p>
                          )}
                          {service.duration_minutes && (
                            <p className="mt-1 text-xs text-brand-500">
                              {service.duration_minutes} minutes
                            </p>
                          )}
                        </div>
                        <p className="font-medium text-brand-700">
                          {service.price.toFixed(2)}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-brand-500">
                    No services have been published yet.
                  </p>
                )}
              </Card>

              <Card>
                <h2 className="mb-4 text-lg font-semibold">
                  Opening hours
                </h2>
                {hours.length > 0 ? (
                  <div className="space-y-2 text-sm">
                    {hours.map((entry) => (
                      <div
                        key={entry.day_of_week}
                        className="flex justify-between gap-4"
                      >
                        <span className="text-brand-700">
                          {dayNames[entry.day_of_week]}
                        </span>
                        <span className="text-brand-500">
                          {entry.is_closed
                            ? "Closed"
                            : (entry.opens_at ?? "") +
                              "–" +
                              (entry.closes_at ?? "")}
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-brand-500">
                    Opening hours have not been published yet.
                  </p>
                )}
              </Card>
            </section>

            <SmartPredictionPanel predictions={predictions} />
          </>
        )}
      </main>

      <Footer />
    </div>
  );
}
