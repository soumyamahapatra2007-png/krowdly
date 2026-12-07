"use client";

import Link from "next/link";
import { Circle, MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import { Icon } from "leaflet";
import { useEffect } from "react";
import type { OccupancyRecord, NearbyBusiness } from "../../lib/businesses";

export type MapBusiness = NearbyBusiness & {
  occupancy: OccupancyRecord | null;
  minimumPrice: number | null;
};

type BusinessMapProps = {
  center: [number, number];
  radiusKm: number;
  businesses: MapBusiness[];
};

const businessIcon = new Icon({
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
});

function MapViewport({ center }: { center: [number, number] }) {
  const map = useMap();

  useEffect(() => {
    map.setView(center);
  }, [center, map]);

  return null;
}

export default function BusinessMap({
  center,
  radiusKm,
  businesses,
}: BusinessMapProps) {
  return (
    <div className="overflow-hidden rounded-xl border border-border">
      <MapContainer
        center={center}
        zoom={13}
        scrollWheelZoom
        className="h-[420px] w-full"
      >
        <MapViewport center={center} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Circle
          center={center}
          radius={radiusKm * 1000}
          pathOptions={{
            color: "#2563eb",
            fillColor: "#60a5fa",
            fillOpacity: 0.2,
          }}
        />
        {businesses.map((business) => (
          <Marker
            key={business.id}
            position={[business.latitude, business.longitude]}
            icon={businessIcon}
          >
            <Popup>
              <div className="min-w-44 text-sm">
                <p className="font-semibold">{business.name}</p>
                <p className="text-xs text-gray-600">
                  {business.category} · {business.distance_km.toFixed(2)} km
                </p>
                {(business.name.startsWith("Sample ·") ||
                  business.name.includes("Demo")) && (
                  <p className="mt-1 text-xs text-amber-700">
                    Development sample · not real-time
                  </p>
                )}
                {business.occupancy && (
                  <p className="mt-1 text-xs text-gray-600">
                    {business.occupancy.crowd_level} ·{" "}
                    {business.occupancy.source === "ai_video"
                      ? "Wait not estimated by AI"
                      : business.occupancy.estimated_wait_minutes + " min wait"}
                  </p>
                )}
                {business.minimumPrice !== null && (
                  <p className="mt-1 text-xs text-gray-600">
                    From {business.minimumPrice.toFixed(2)}
                  </p>
                )}
                <Link
                  href={"/business/" + business.id}
                  className="mt-2 inline-block text-xs font-medium text-blue-700 underline"
                >
                  View details
                </Link>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
