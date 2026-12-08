"use client";

import Link from "next/link";
import { ArrowRight, Camera, Hand, MapPin } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

type Rotation = {
  latitude: number;
  longitude: number;
};

type Ring = [number, number][];

type WorldFeature = {
  type: "Feature";
  properties?: { name?: string };
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: Ring[] | Ring[][];
  };
};

type WorldData = {
  type: "FeatureCollection";
  features: WorldFeature[];
};

type CountrySelection = {
  name: string;
  latitude: number;
  longitude: number;
};

type ProjectedPoint = {
  x: number;
  y: number;
  depth: number;
};

const WORLD_GEOJSON_URL =
  "https://raw.githubusercontent.com/datasets/geo-boundaries-world-110m/main/countries.geojson";
const GLOBE_CENTER = { x: 160, y: 106 };
const GLOBE_RADIUS = 78;
const COUNTRY_STORAGE_KEY = "krowdly-country-selection";

function clamp(value: number, min: number, max: number) {
  return Math.max(min, Math.min(max, value));
}

function degrees(value: number) {
  return (value * Math.PI) / 180;
}

function ringsForFeature(feature: WorldFeature): Ring[] {
  return feature.geometry.type === "Polygon"
    ? (feature.geometry.coordinates as Ring[])
    : (feature.geometry.coordinates as Ring[][]).flat();
}

function countryCenter(feature: WorldFeature): CountrySelection {
  const points = ringsForFeature(feature).flat();
  const [longitude, latitude] = points.reduce(
    ([sumLongitude, sumLatitude], [pointLongitude, pointLatitude]) => [
      sumLongitude + pointLongitude,
      sumLatitude + pointLatitude,
    ],
    [0, 0]
  );

  return {
    name: feature.properties?.name ?? "Unknown country",
    longitude: points.length ? longitude / points.length : 0,
    latitude: points.length ? latitude / points.length : 0,
  };
}

function projectPoint(
  [longitude, latitude]: [number, number],
  rotation: Rotation
): ProjectedPoint {
  const lambda = degrees(longitude - rotation.longitude);
  const phi = degrees(latitude);
  const phi0 = degrees(rotation.latitude);
  const sinPhi = Math.sin(phi);
  const cosPhi = Math.cos(phi);
  const sinPhi0 = Math.sin(phi0);
  const cosPhi0 = Math.cos(phi0);
  const depth = sinPhi0 * sinPhi + cosPhi0 * cosPhi * Math.cos(lambda);

  return {
    x: GLOBE_CENTER.x + GLOBE_RADIUS * cosPhi * Math.sin(lambda),
    y:
      GLOBE_CENTER.y -
      GLOBE_RADIUS * (cosPhi0 * sinPhi - sinPhi0 * cosPhi * Math.cos(lambda)),
    depth,
  };
}

function ringPath(ring: Ring, rotation: Rotation) {
  const step = Math.max(1, Math.ceil(ring.length / 150));
  const sampled = ring.filter((_, index) => index % step === 0);

  return (
    sampled
      .map((point, index) => {
        const projected = projectPoint(point, rotation);
        return `${index === 0 ? "M" : "L"}${projected.x.toFixed(2)},${projected.y.toFixed(2)}`;
      })
      .join(" ") + " Z"
  );
}

function featurePath(feature: WorldFeature, rotation: Rotation) {
  return ringsForFeature(feature)
    .map((ring) => ringPath(ring, rotation))
    .join(" ");
}

function parseStoredSelection(): CountrySelection | null {
  if (typeof window === "undefined") return null;

  try {
    const value = window.localStorage.getItem(COUNTRY_STORAGE_KEY);
    if (!value) return null;
    const parsed = JSON.parse(value) as Partial<CountrySelection>;
    if (
      typeof parsed.name !== "string" ||
      typeof parsed.latitude !== "number" ||
      typeof parsed.longitude !== "number"
    ) {
      return null;
    }
    return parsed as CountrySelection;
  } catch {
    return null;
  }
}

export function InteractiveGlobe() {
  const [world, setWorld] = useState<WorldFeature[]>([]);
  const [rotation, setRotation] = useState<Rotation>({
    latitude: 22,
    longitude: 78,
  });
  const [selectedCountry, setSelectedCountry] =
    useState<CountrySelection | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const startRef = useRef({
    x: 0,
    y: 0,
    rotation: { latitude: 22, longitude: 78 },
  });

  useEffect(() => {
    const controller = new AbortController();
    const selectionTimer = window.setTimeout(() => {
      setSelectedCountry(parseStoredSelection());
    }, 0);

    fetch(WORLD_GEOJSON_URL, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error("World data could not be loaded");
        return response.json() as Promise<WorldData>;
      })
      .then((data) => setWorld(data.features))
      .catch(() => undefined);

    return () => {
      window.clearTimeout(selectionTimer);
      controller.abort();
    };
  }, []);

  const frontCountry = useMemo(() => {
    let closest: { selection: CountrySelection; depth: number } | null = null;

    for (const feature of world) {
      const selection = countryCenter(feature);
      const projected = projectPoint(
        [selection.longitude, selection.latitude],
        rotation
      );

      if (projected.depth > 0 && (!closest || projected.depth > closest.depth)) {
        closest = { selection, depth: projected.depth };
      }
    }

    return closest?.selection ?? selectedCountry ?? null;
  }, [rotation, selectedCountry, world]);

  function handlePointerDown(event: React.PointerEvent<HTMLDivElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    startRef.current = { x: event.clientX, y: event.clientY, rotation };
    setSelectedCountry(null);
    setIsDragging(true);
  }

  function handlePointerMove(event: React.PointerEvent<HTMLDivElement>) {
    if (!isDragging) return;

    const deltaX = event.clientX - startRef.current.x;
    const deltaY = event.clientY - startRef.current.y;
    setRotation({
      latitude: clamp(startRef.current.rotation.latitude - deltaY * 0.24, -62, 62),
      longitude: startRef.current.rotation.longitude + deltaX * 0.42,
    });
  }

  function handlePointerUp(event: React.PointerEvent<HTMLDivElement>) {
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    setIsDragging(false);
  }

  function selectCountry(feature: WorldFeature) {
    const selection = countryCenter(feature);
    setRotation({
      latitude: clamp(selection.latitude, -62, 62),
      longitude: selection.longitude,
    });
    chooseCountry(selection);
  }

  function chooseCountry(selection: CountrySelection | null) {
    if (!selection) return;
    setSelectedCountry(selection);
    window.localStorage.setItem(COUNTRY_STORAGE_KEY, JSON.stringify(selection));
  }

  const displayCountry = selectedCountry ?? frontCountry;

  return (
    <div
      className={`crowdcheck-globe-stage ${isDragging ? "is-dragging" : ""}`}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerCancel={handlePointerUp}
      role="application"
      aria-label="Interactive Earth globe. Drag to rotate and select a country."
    >
      <div className="crowdcheck-globe-stars" aria-hidden="true" />

      <div className="crowdcheck-globe-country-popover" aria-live="polite">
        <span className="crowdcheck-globe-country-kicker">
          {selectedCountry ? "Selected country" : "Facing now"}
        </span>
        <strong>{displayCountry?.name ?? "Loading Earth…"}</strong>
        {displayCountry && (
          <Link
            href="/dashboard"
            className="crowdcheck-globe-country-action"
            onClick={() => chooseCountry(displayCountry)}
          >
            Use this country <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        )}
      </div>

      <svg
        className="crowdcheck-globe-map"
        viewBox="0 0 320 220"
        aria-hidden="true"
      >
        <defs>
          <radialGradient id="earth-ocean" cx="32%" cy="26%">
            <stop offset="0%" stopColor="#38bdf8" />
            <stop offset="48%" stopColor="#0e7490" />
            <stop offset="100%" stopColor="#082f49" />
          </radialGradient>
          <linearGradient id="earth-land" x1="0" x2="1" y1="0" y2="1">
            <stop offset="0%" stopColor="#bbf7d0" />
            <stop offset="100%" stopColor="#15803d" />
          </linearGradient>
          <clipPath id="earth-clip">
            <circle cx={GLOBE_CENTER.x} cy={GLOBE_CENTER.y} r={GLOBE_RADIUS} />
          </clipPath>
          <filter id="earth-glow" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <circle
          className="crowdcheck-globe-aura"
          cx={GLOBE_CENTER.x}
          cy={GLOBE_CENTER.y}
          r={GLOBE_RADIUS + 5}
          filter="url(#earth-glow)"
        />
        <circle
          className="crowdcheck-globe-ocean"
          cx={GLOBE_CENTER.x}
          cy={GLOBE_CENTER.y}
          r={GLOBE_RADIUS}
          fill="url(#earth-ocean)"
        />

        <g clipPath="url(#earth-clip)">
          {Array.from({ length: 7 }, (_, index) => {
            const longitude = -150 + index * 50;
            const points = Array.from({ length: 25 }, (_, pointIndex) =>
              projectPoint([longitude, -90 + pointIndex * 7.5], rotation)
            );
            return (
              <path
                key={`longitude-${longitude}`}
                className="crowdcheck-globe-grid-line"
                d={points
                  .map(
                    (point, pointIndex) =>
                      `${pointIndex ? "L" : "M"}${point.x},${point.y}`
                  )
                  .join(" ")}
              />
            );
          })}
          {Array.from({ length: 5 }, (_, index) => {
            const latitude = -60 + index * 30;
            const points = Array.from({ length: 37 }, (_, pointIndex) =>
              projectPoint([-180 + pointIndex * 10, latitude], rotation)
            );
            return (
              <path
                key={`latitude-${latitude}`}
                className="crowdcheck-globe-grid-line"
                d={points
                  .map(
                    (point, pointIndex) =>
                      `${pointIndex ? "L" : "M"}${point.x},${point.y}`
                  )
                  .join(" ")}
              />
            );
          })}

          {world.map((feature, index) => {
            const center = countryCenter(feature);
            const depth = projectPoint(
              [center.longitude, center.latitude],
              rotation
            ).depth;
            const name = feature.properties?.name ?? `country-${index}`;

            return (
              <path
                key={`${name}-${index}`}
                className={
                  "crowdcheck-country-shape" +
                  (selectedCountry?.name === name ? " is-selected" : "")
                }
                d={featurePath(feature, rotation)}
                opacity={depth > 0 ? 0.92 : 0.16}
                onClick={(event) => {
                  event.stopPropagation();
                  selectCountry(feature);
                }}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    selectCountry(feature);
                  }
                }}
                role="button"
                tabIndex={0}
                aria-label={`Select ${name}`}
              />
            );
          })}
        </g>

        <circle
          className="crowdcheck-globe-highlight"
          cx={GLOBE_CENTER.x - 30}
          cy={GLOBE_CENTER.y - 38}
          r="19"
        />
        <circle
          className="crowdcheck-globe-center-pin"
          cx={GLOBE_CENTER.x}
          cy={GLOBE_CENTER.y}
          r="3.5"
        />
      </svg>

      <div className="crowdcheck-globe-orbit orbit-one" aria-hidden="true" />
      <div className="crowdcheck-globe-orbit orbit-two" aria-hidden="true" />

      <div className="crowdcheck-camera-3d" aria-hidden="true">
        <Camera className="h-5 w-5" />
        <span className="crowdcheck-camera-lens" />
        <span className="crowdcheck-camera-signal" />
      </div>

      <div className="crowdcheck-globe-hint">
        <Hand className="h-3.5 w-3.5" />
        <span>Drag Earth · tap a country</span>
      </div>

      <div className="crowdcheck-globe-location-note">
        <MapPin className="h-3.5 w-3.5" />
        <span>Choose a country first, then use your location</span>
      </div>
    </div>
  );
}
