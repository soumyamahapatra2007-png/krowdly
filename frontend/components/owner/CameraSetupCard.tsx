"use client";

import { useEffect, useState } from "react";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import {
  createBusinessCamera,
  deleteBusinessCamera,
  getBusinessCameras,
  updateBusinessCameraPermission,
  updateBusinessCamera,
  type CameraRecord,
} from "../../lib/businesses";

type CameraSetupCardProps = {
  businessId: number | null;
  businessName: string | undefined;
};

const inputClassName =
  "mt-1 w-full rounded-md border border-border bg-background px-3 py-2 text-sm text-foreground";

function sourceLabel(sourceType: string) {
  return sourceType === "recorded_mp4"
    ? "Recorded MP4 demo"
    : "Local AI worker / RTSP CCTV";
}

export function CameraSetupCard({
  businessId,
  businessName,
}: CameraSetupCardProps) {
  const [cameras, setCameras] = useState<CameraRecord[]>([]);
  const [name, setName] = useState("");
  const [sourceType, setSourceType] = useState("local_worker");
  const [permissionGranted, setPermissionGranted] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadCameras() {
      if (!businessId) {
        setCameras([]);
        return;
      }

      setIsLoading(true);
      setError(null);
      try {
        const loaded = await getBusinessCameras(businessId);
        if (active) {
          setCameras(loaded);
        }
      } catch (loadError: unknown) {
        if (active) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load camera settings."
          );
        }
      } finally {
        if (active) {
          setIsLoading(false);
        }
      }
    }

    void loadCameras();
    return () => {
      active = false;
    };
  }, [businessId]);

  async function handleAddCamera(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!businessId || name.trim().length < 2) {
      setError("Enter a camera name with at least 2 characters.");
      return;
    }

    setIsSaving(true);
    setError(null);
    try {
      const camera = await createBusinessCamera(businessId, {
        name: name.trim(),
        source_type: sourceType,
        owner_consent_granted: permissionGranted,
      });
      setCameras((current) => [...current, camera]);
      setName("");
      setPermissionGranted(false);
    } catch (saveError: unknown) {
      setError(
        saveError instanceof Error
          ? saveError.message
          : "We could not register this camera."
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function toggleCamera(camera: CameraRecord) {
    if (!businessId) return;

    if (!camera.owner_consent_granted) {
      setError("Grant owner permission before enabling this camera.");
      return;
    }

    setError(null);
    try {
      const updated = await updateBusinessCamera(businessId, camera.id, {
        is_active: !camera.is_active,
      });
      setCameras((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch (updateError: unknown) {
      setError(
        updateError instanceof Error
          ? updateError.message
          : "We could not update this camera."
      );
    }
  }

  async function togglePermission(camera: CameraRecord) {
    if (!businessId) return;

    setError(null);
    try {
      const updated = await updateBusinessCameraPermission(
        businessId,
        camera.id,
        !camera.owner_consent_granted
      );
      setCameras((current) =>
        current.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch (permissionError: unknown) {
      setError(
        permissionError instanceof Error
          ? permissionError.message
          : "We could not update camera permission."
      );
    }
  }

  async function removeCamera(camera: CameraRecord) {
    if (!businessId) return;
    if (!window.confirm(`Remove ${camera.name} from this business?`)) return;

    setError(null);
    try {
      await deleteBusinessCamera(businessId, camera.id);
      setCameras((current) =>
        current.filter((item) => item.id !== camera.id)
      );
    } catch (deleteError: unknown) {
      setError(
        deleteError instanceof Error
          ? deleteError.message
          : "We could not remove this camera."
      );
    }
  }

  return (
    <section className="mb-8">
      <Card>
        <h2 className="mb-2 text-lg font-semibold">CCTV camera connection</h2>
        <p className="mb-4 text-sm text-brand-500">
          {businessName
            ? `Register cameras for ${businessName}.`
            : "Register a camera after creating a business."} Camera passwords
          and RTSP addresses must stay on the local AI worker, never in this
          website. Krowdly does not receive or store raw camera frames; it
          stores only anonymous occupancy metadata such as counts, status, and
          timestamps.
        </p>

        {!businessId ? (
          <p className="text-sm text-brand-500">
            Create or select a business before adding a camera.
          </p>
        ) : (
          <>
            <form
              onSubmit={handleAddCamera}
              className="grid grid-cols-1 gap-3 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] md:items-end"
            >
              <label className="block text-sm text-brand-700">
                Camera name
                <input
                  required
                  minLength={2}
                  maxLength={100}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Main entrance camera"
                  className={inputClassName}
                />
              </label>
              <label className="block text-sm text-brand-700">
                Source type
                <select
                  value={sourceType}
                  onChange={(event) => setSourceType(event.target.value)}
                  className={inputClassName}
                >
                  <option value="local_worker">
                    Local AI worker / RTSP CCTV
                  </option>
                  <option value="recorded_mp4">Recorded MP4 demo</option>
                </select>
              </label>
              <Button type="submit" disabled={isSaving}>
                {isSaving ? "Adding..." : "Add camera"}
              </Button>
              <label className="flex items-start gap-2 text-xs text-brand-600 md:col-span-3">
                <input
                  type="checkbox"
                  checked={permissionGranted}
                  onChange={(event) => setPermissionGranted(event.target.checked)}
                  required
                  className="mt-0.5"
                />
                <span>
                  I own or manage this camera, or have permission from the venue
                  owner. Krowdly may process anonymous occupancy metadata;
                  raw video frames and camera passwords stay on the local
                  worker and are never uploaded to Krowdly.
                </span>
              </label>
            </form>

            {error && (
              <p className="mt-3 text-sm text-red-700" role="alert">
                {error}
              </p>
            )}

            <div className="mt-6 space-y-3">
              {isLoading ? (
                <p className="text-sm text-brand-500">Loading cameras...</p>
              ) : cameras.length === 0 ? (
                <p className="text-sm text-brand-500">
                  No cameras registered yet.
                </p>
              ) : (
                cameras.map((camera) => (
                  <div
                    key={camera.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border p-3"
                  >
                    <div>
                      <p className="text-sm font-medium text-brand-800">
                        {camera.name}
                      </p>
                      <p className="text-xs text-brand-500">
                        Camera ID {camera.id} · {sourceLabel(camera.source_type)}
                        {" · "}
                        {camera.status}
                      </p>
                      <p
                        className={
                          "mt-1 text-xs font-medium " +
                          (camera.owner_consent_granted
                            ? "text-emerald-700"
                            : "text-amber-700")
                        }
                      >
                        {camera.owner_consent_granted
                          ? "Permission granted"
                          : "Permission required before activation"}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => void togglePermission(camera)}
                      >
                        {camera.owner_consent_granted
                          ? "Revoke permission"
                          : "Grant permission"}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => void toggleCamera(camera)}
                      >
                        {camera.is_active ? "Disable" : "Enable worker"}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => void removeCamera(camera)}
                      >
                        Remove
                      </Button>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="mt-5 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">
              <p className="font-medium">How the live connection will work</p>
              <p className="mt-1 text-xs leading-5">
                1. Grant permission above. 2. Install the Krowdly worker on
                a computer that can reach the CCTV network. 3. Enter the RTSP
                address and password only inside that worker. 4. Pair the
                worker with this camera and enable it. The browser never
                connects directly to CCTV or receives its password. The
                worker processes frames in memory and sends only anonymous
                occupancy metadata; Krowdly stores no footage.
              </p>
              {businessId && (
                <p className="mt-2 text-xs text-blue-800">
                  Worker business ID: <code>{businessId}</code>
                </p>
              )}
            </div>
          </>
        )}
      </Card>
    </section>
  );
}
