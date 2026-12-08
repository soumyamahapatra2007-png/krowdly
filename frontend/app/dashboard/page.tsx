"use client";

import { type FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import { Header } from "../../components/layout/header";
import { Footer } from "../../components/layout/footer";
import { Card } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { DeleteAccountCard } from "../../components/account/DeleteAccountCard";
import { useAuthSession } from "../../lib/auth";
import { categories as categoryCatalog } from "../../lib/data";
import {
  getNearbyBusinesses,
  getBusinessServices,
  getLatestOccupancy,
  type BusinessService,
  type NearbyBusiness,
  type OccupancyRecord,
} from "../../lib/businesses";

type Coordinates = {
  latitude: number;
  longitude: number;
};

type LocationState =
  | "idle"
  | "requesting"
  | "ready"
  | "error"
  | "unsupported";

type CustomerBusiness = NearbyBusiness & {
  occupancy: OccupancyRecord | null;
  services: BusinessService[];
  minimumPrice: number | null;
};

type SortOption = "distance" | "price" | "crowd" | "wait";

type CountrySelection = {
  name: string;
  latitude: number;
  longitude: number;
};

const BusinessMap = dynamic(
  () => import("../../components/maps/BusinessMap"),
  {
    ssr: false,
    loading: () => (
      <div className="flex h-[420px] items-center justify-center rounded-xl border border-border bg-white text-sm text-brand-500">
        Loading map...
      </div>
    ),
  }
);

export default function CustomerDashboard() {
  const session = useAuthSession();
  const [radius, setRadius] = useState<10 | 15 | 20>(15);
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [sortBy, setSortBy] = useState<SortOption>("distance");
  const [coordinates, setCoordinates] = useState<Coordinates | null>(null);
  const [locationState, setLocationState] = useState<LocationState>("idle");
  const [locationMessage, setLocationMessage] = useState<string | null>(null);
  const [manualLatitude, setManualLatitude] = useState("");
  const [manualLongitude, setManualLongitude] = useState("");
  const [manualCoordinateError, setManualCoordinateError] = useState<
    string | null
  >(null);
  const [selectedCountry, setSelectedCountry] =
    useState<CountrySelection | null>(null);
  const [businesses, setBusinesses] = useState<CustomerBusiness[]>([]);
  const [isLoadingBusinesses, setIsLoadingBusinesses] = useState(false);
  const [businessError, setBusinessError] = useState<string | null>(null);

  useEffect(() => {
    const selectionTimer = window.setTimeout(() => {
      try {
        const storedCountry = window.localStorage.getItem(
          "krowdly-country-selection"
        );
        if (storedCountry) {
          const parsed = JSON.parse(storedCountry) as Partial<CountrySelection>;
          if (
            typeof parsed.name === "string" &&
            typeof parsed.latitude === "number" &&
            typeof parsed.longitude === "number"
          ) {
            setSelectedCountry(parsed as CountrySelection);
          }
        }
      } catch {
        setSelectedCountry(null);
      }

    }, 0);

    return () => window.clearTimeout(selectionTimer);
  }, []);

  useEffect(() => {
    if (!coordinates) {
      return;
    }

    let isActive = true;

    getNearbyBusinesses(coordinates.latitude, coordinates.longitude, radius)
      .then(async (response) => {
        const businessesWithOccupancy = await Promise.all(
          response.businesses.map(async (business) => {
            const [occupancy, services] = await Promise.all([
              getLatestOccupancy(business.id).catch(() => null),
              getBusinessServices(business.id).catch(() => []),
            ]);

            return {
              ...business,
              occupancy,
              services,
              minimumPrice:
                services.length > 0
                  ? Math.min(...services.map((service) => service.price))
                  : null,
            };
          })
        );

        if (isActive) {
          setBusinesses(businessesWithOccupancy);
        }
      })
      .catch((error: unknown) => {
        if (isActive) {
          setBusinessError(
            error instanceof Error
              ? error.message
              : "We could not load nearby businesses."
          );
          setBusinesses([]);
        }
      })
      .finally(() => {
        if (isActive) {
          setIsLoadingBusinesses(false);
        }
      });

    return () => {
      isActive = false;
    };
  }, [coordinates, radius]);

  function handleRadiusChange(value: 10 | 15 | 20) {
    setRadius(value);

    if (coordinates) {
      setIsLoadingBusinesses(true);
      setBusinessError(null);
    }
  }

  function requestBrowserLocation() {
    if (!("geolocation" in navigator)) {
      setLocationState("unsupported");
      setLocationMessage(
        "Your browser does not provide location access. Enter coordinates below instead."
      );
      return;
    }

    setLocationState("requesting");
    setLocationMessage(null);
    setManualCoordinateError(null);

    navigator.geolocation.getCurrentPosition(
      ({ coords: position }) => {
        setIsLoadingBusinesses(true);
        setBusinessError(null);
        setCoordinates({
          latitude: position.latitude,
          longitude: position.longitude,
        });
        setLocationState("ready");
        setLocationMessage("Using your browser location.");
      },
      (error) => {
        setLocationState("error");
        setLocationMessage(
          error.code === error.PERMISSION_DENIED
            ? "Location permission was not granted. Enter coordinates below instead."
            : "We could not determine your location. Enter coordinates below instead."
        );
      },
      {
        enableHighAccuracy: false,
        maximumAge: 300000,
        timeout: 10000,
      }
    );
  }

  function useManualCoordinates(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const latitude = Number(manualLatitude.trim());
    const longitude = Number(manualLongitude.trim());

    if (
      !manualLatitude.trim() ||
      !manualLongitude.trim() ||
      !Number.isFinite(latitude) ||
      latitude < -90 ||
      latitude > 90 ||
      !Number.isFinite(longitude) ||
      longitude < -180 ||
      longitude > 180
    ) {
      setManualCoordinateError(
        "Enter a latitude from -90 to 90 and a longitude from -180 to 180."
      );
      return;
    }

    setManualCoordinateError(null);
    setIsLoadingBusinesses(true);
    setBusinessError(null);
    setLocationState("ready");
    setLocationMessage("Using the coordinates you entered.");
    setCoordinates({ latitude, longitude });
  }

  const filtered = businesses
    .filter((business) =>
    business.name.toLowerCase().includes(searchQuery.toLowerCase()) &&
    (categoryFilter === "all" || business.category === categoryFilter)
    )
    .sort((first, second) => {
      if (sortBy === "distance") {
        return first.distance_km - second.distance_km;
      }

      if (sortBy === "price") {
        return (
          (first.minimumPrice ?? Number.POSITIVE_INFINITY) -
          (second.minimumPrice ?? Number.POSITIVE_INFINITY)
        );
      }

      if (sortBy === "wait") {
        return (
          (first.occupancy?.source === "ai_video"
            ? Number.POSITIVE_INFINITY
            : first.occupancy?.estimated_wait_minutes ??
            Number.POSITIVE_INFINITY) -
          (second.occupancy?.source === "ai_video"
            ? Number.POSITIVE_INFINITY
            : second.occupancy?.estimated_wait_minutes ??
            Number.POSITIVE_INFINITY)
        );
      }

      const crowdRank: Record<string, number> = {
        Low: 1,
        low: 1,
        Moderate: 2,
        moderate: 2,
        Busy: 3,
        busy: 3,
        "Very Busy": 4,
        "very busy": 4,
      };

      return (
        (crowdRank[first.occupancy?.crowd_level ?? ""] ??
          Number.POSITIVE_INFINITY) -
        (crowdRank[second.occupancy?.crowd_level ?? ""] ??
          Number.POSITIVE_INFINITY)
      );
    });
  const availableCategories = Array.from(
    new Set([
      ...categoryCatalog.map((category) => category.name),
      ...businesses.map((business) => business.category),
    ])
  ).sort();

  return (
    <div className="min-h-screen bg-brand-50">
      <Header
        title="Krowdly"
        onSearch={(query) => setSearchQuery(query)}
      />

      <main className="mx-auto max-w-7xl px-4 py-12">
        <section className="mb-8">
          <Card className="crowdcheck-location-panel">
            <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-brand-500">
                  Find your next stop
                </p>
                <h2 className="text-2xl font-bold tracking-tight text-brand-800">
                  Nearby businesses
                </h2>
                <p className="mt-2 max-w-2xl text-sm text-brand-500">
                  Start with a country context, then use your live location or
                  enter coordinates to explore the local crowd.
                </p>
              </div>
              <span className="crowdcheck-location-status">
                {coordinates ? "Location ready" : "Location not selected"}
              </span>
            </div>

            {selectedCountry && (
              <div className="crowdcheck-country-context mb-6">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-500">
                    Globe selection
                  </p>
                  <p className="mt-1 text-sm font-semibold text-brand-800">
                    Default country: {selectedCountry.name}
                  </p>
                </div>
                <p className="text-xs text-brand-500">
                  Use your location or enter coordinates below to choose the
                  exact address.
                </p>
              </div>
            )}

            <p className="mb-4 max-w-2xl text-sm text-brand-500">
              The backend needs your location to find businesses nearby. Choose
              whether to share it, or enter coordinates manually below.
            </p>

            <div className="mb-6 flex flex-wrap items-center gap-3">
              <Button
                onClick={requestBrowserLocation}
                disabled={locationState === "requesting"}
              >
                {locationState === "requesting"
                  ? "Requesting location..."
                  : "Use my location"}
              </Button>
              {locationMessage && (
                <p className="text-sm text-brand-500" role="status">
                  {locationMessage}
                </p>
              )}
            </div>

            <form
              onSubmit={useManualCoordinates}
              className="crowdcheck-coordinate-form mb-6 grid gap-3 rounded-2xl border border-border p-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
            >
              <label className="text-sm text-brand-700">
                Latitude
                <input
                  type="number"
                  inputMode="decimal"
                  step="any"
                  value={manualLatitude}
                  onChange={(event) => setManualLatitude(event.target.value)}
                  placeholder="e.g. 20.2961"
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </label>
              <label className="text-sm text-brand-700">
                Longitude
                <input
                  type="number"
                  inputMode="decimal"
                  step="any"
                  value={manualLongitude}
                  onChange={(event) => setManualLongitude(event.target.value)}
                  placeholder="e.g. 85.8245"
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                />
              </label>
              <Button type="submit" variant="outline">
                Use coordinates
              </Button>
              {manualCoordinateError && (
                <p className="text-sm text-red-700 sm:col-span-3" role="alert">
                  {manualCoordinateError}
                </p>
              )}
            </form>

            <div className="crowdcheck-radius-controls mb-6 grid grid-cols-1 gap-3 sm:grid-cols-3">
              {([10, 15, 20] as const).map((value) => (
                <Button
                  key={value}
                  variant={radius === value ? "default" : "outline"}
                  size="sm"
                  onClick={() => handleRadiusChange(value)}
                >
                  {value} km
                </Button>
              ))}
            </div>

            <p className="mb-4 text-sm text-brand-500">
              {coordinates
                ? `Showing backend businesses within ${radius} km of the selected location.`
                : "Choose a location to search the backend."}
            </p>

            <div className="crowdcheck-filter-controls mb-4 grid gap-3 sm:grid-cols-2">
              <label className="block text-sm text-brand-700">
                Filter by category
                <select
                  value={categoryFilter}
                  onChange={(event) => setCategoryFilter(event.target.value)}
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                >
                  <option value="all">All categories</option>
                  {availableCategories.map((category) => (
                    <option key={category} value={category}>
                      {category}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block text-sm text-brand-700">
                Sort by
                <select
                  value={sortBy}
                  onChange={(event) =>
                    setSortBy(event.target.value as SortOption)
                  }
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-brand-600"
                >
                  <option value="distance">Distance</option>
                  <option value="price">Lowest available price</option>
                  <option value="crowd">Lowest crowd level</option>
                  <option value="wait">Shortest waiting time</option>
                </select>
              </label>
            </div>

            {businessError && (
              <p className="mb-4 text-sm text-red-700" role="alert">
                {businessError}
              </p>
            )}

            {isLoadingBusinesses && (
              <p className="py-8 text-center text-sm text-brand-500" role="status">
                Loading nearby businesses...
              </p>
            )}

            {!isLoadingBusinesses && coordinates && (
              <section className="mb-6">
                <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
                  <h3 className="font-semibold text-brand-800">Nearby map</h3>
                  <p className="text-xs text-brand-500">
                    OpenStreetMap data · markers match the filters below
                  </p>
                </div>
                <BusinessMap
                  center={[coordinates.latitude, coordinates.longitude]}
                  radiusKm={radius}
                  businesses={filtered}
                />
              </section>
            )}

            {!isLoadingBusinesses && (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {filtered.map((business, index) => (
                  <Link
                    key={business.id}
                    href={"/business/" + business.id}
                    className="block h-full"
                  >
                    <Card
                      className="crowdcheck-reveal flex h-full flex-col"
                      style={{ animationDelay: `${index * 80}ms` }}
                    >
                    <div className="mb-3 flex items-center justify-between gap-2">
                      <h3 className="font-medium text-brand-800">
                        {business.name}
                      </h3>
                      <span className="rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-700">
                        {business.occupancy
                          ? business.occupancy.crowd_level
                          : "Crowd data unavailable"}
                      </span>
                    </div>

                    <div className="mb-2 text-xs text-brand-500">
                      {business.distance_km.toFixed(2)} km away · {business.category}
                    </div>

                    <p className="mb-3 text-xs text-brand-500">
                      {business.address}
                    </p>

                      {(business.name.startsWith("Sample ·") ||
                        business.name.includes("Demo")) && (
                      <p className="mb-3 rounded-md bg-amber-50 px-2.5 py-2 text-xs text-amber-800">
                        Development sample · occupancy is not real-time.
                      </p>
                    )}

                    <div className="mb-3 grid grid-cols-2 gap-2 text-xs text-brand-500">
                      <span>
                        People: {business.occupancy?.people_count ?? "Not available"}
                      </span>
                      <span>
                        Capacity: {business.occupancy?.capacity ?? "Not available"}
                      </span>
                      <span>
                        Wait:{" "}
                        {business.occupancy
                          ? business.occupancy.source === "ai_video"
                            ? "Not estimated by AI"
                            : business.occupancy.estimated_wait_minutes +
                              " min"
                          : "Not available"}
                      </span>
                      <span>
                        Price: {" "}
                        {business.minimumPrice === null
                          ? "Not available"
                          : "From ₹" + business.minimumPrice.toFixed(2)}
                      </span>
                    </div>

                    <p className="mt-auto text-xs text-brand-500">
                      Services: {" "}
                      {business.services.length > 0
                        ? business.services
                            .map((service) => service.name)
                            .join(" · ")
                        : "Not available from the current backend response."}
                    </p>

                    <div className="mt-3 border-t border-border pt-3 text-xs text-brand-400">
                      <p>Status: Not available</p>
                      <p className="mt-1">Hours: Not available</p>
                    </div>
                    </Card>
                  </Link>
                ))}
              </div>
            )}

            {!isLoadingBusinesses && coordinates && filtered.length === 0 && (
              <p className="py-8 text-center text-sm text-gray-500">
                No backend businesses found for this location and radius.
              </p>
            )}
          </Card>
        </section>

        <section className="mt-12 border-t border-border pt-12">
          <h2 className="mb-4 text-lg font-semibold">
            Historical Crowd Trends
          </h2>

          <Card>
            <p className="text-sm text-brand-500">
              Historical crowd data is not available from the current backend
              API yet.
            </p>
          </Card>
        </section>

        {session?.user.role === "customer" && (
          <section className="mt-12 border-t border-border pt-12">
            <DeleteAccountCard accountType="customer" />
          </section>
        )}
      </main>

      <Footer />
    </div>
  );
}
