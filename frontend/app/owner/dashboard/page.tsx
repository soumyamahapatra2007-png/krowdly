"use client";

import { type FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { Header } from "../../../components/layout/header";
import { Footer } from "../../../components/layout/footer";
import { CameraSetupCard } from "../../../components/owner/CameraSetupCard";
import { WaitingTimeSettingsCard } from "../../../components/owner/WaitingTimeSettingsCard";
import { SmartPredictionPanel } from "../../../components/predictions/SmartPredictionPanel";
import { SecurityScheduleCard } from "../../../components/owner/SecurityScheduleCard";
import { PhoneVerificationCard } from "../../../components/owner/PhoneVerificationCard";
import { Card } from "../../../components/ui/card";
import { Button } from "../../../components/ui/button";
import { DeleteAccountCard } from "../../../components/account/DeleteAccountCard";
import { HistoricalChart } from "../../../components/charts/HistoricalChart";
import { categories } from "../../../lib/data";
import {
  createBusiness,
  createBusinessService,
  deleteBusiness,
  deleteBusinessService,
  getAlertSettings,
  getSecurityAlerts,
  getBusinessHours,
  getBusinessServices,
  getLatestOccupancy,
  getMyBusinesses,
  getOccupancyHistory,
  getSmartPredictions,
  submitOccupancy,
  updateAlertSettings,
  updateBusiness,
  updateBusinessHours,
  updateBusinessService,
  type BackendBusiness,
  type BusinessHours,
  type BusinessService,
  type OccupancyRecord,
  type SecurityAlert,
  type SmartPredictionResponse,
} from "../../../lib/businesses";
import { useAuthSession } from "../../../lib/auth";

type BusinessForm = {
  name: string;
  category: string;
  description: string;
  address: string;
  capacity: string;
  latitude: string;
  longitude: string;
  phone: string;
};

type OccupancyForm = {
  peopleCount: string;
  capacity: string;
  crowdLevel: string;
  estimatedWaitMinutes: string;
};

type ServiceForm = {
  name: string;
  description: string;
  price: string;
  durationMinutes: string;
};

type AlertSettingsForm = {
  enabled: boolean;
  afterHoursEnabled: boolean;
  occupancyThresholdPercent: string;
  gracePeriodMinutes: string;
  requiredConfirmedFrames: string;
  emptyFramesToClear: string;
  smsEnabled: boolean;
};

const emptyBusinessForm: BusinessForm = {
  name: "",
  category: "",
  description: "",
  address: "",
  capacity: "",
  latitude: "",
  longitude: "",
  phone: "",
};

const emptyOccupancyForm: OccupancyForm = {
  peopleCount: "",
  capacity: "",
  crowdLevel: "Moderate",
  estimatedWaitMinutes: "",
};

const emptyServiceForm: ServiceForm = {
  name: "",
  description: "",
  price: "",
  durationMinutes: "",
};

const defaultAlertSettings: AlertSettingsForm = {
  enabled: false,
  afterHoursEnabled: false,
  occupancyThresholdPercent: "90",
  gracePeriodMinutes: "10",
  requiredConfirmedFrames: "3",
  emptyFramesToClear: "3",
  smsEnabled: true,
};

const dayNames = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

function createDefaultHours(): BusinessHours[] {
  return Array.from({ length: 7 }, (_, dayOfWeek) => ({
    day_of_week: dayOfWeek,
    is_closed: false,
    opens_at: "09:00",
    closes_at: "18:00",
  }));
}

function normalizeTimeInput(value: string | null) {
  return value ? value.slice(0, 5) : "";
}

const inputClassName =
  "mt-1 w-full rounded-md border border-gray-300 px-3 py-2 text-sm outline-none focus:border-brand-600";

export default function OwnerDashboard() {
  const session = useAuthSession();
  const [businesses, setBusinesses] = useState<BackendBusiness[]>([]);
  const [selectedBusinessId, setSelectedBusinessId] = useState<number | null>(
    null
  );
  const [businessForm, setBusinessForm] =
    useState<BusinessForm>(emptyBusinessForm);
  const [isCustomCategory, setIsCustomCategory] = useState(false);
  const [hoursForm, setHoursForm] = useState<BusinessHours[]>(
    createDefaultHours()
  );
  const [services, setServices] = useState<BusinessService[]>([]);
  const [serviceForm, setServiceForm] =
    useState<ServiceForm>(emptyServiceForm);
  const [editingServiceId, setEditingServiceId] = useState<number | null>(
    null
  );
  const [alertSettings, setAlertSettings] =
    useState<AlertSettingsForm>(defaultAlertSettings);
  const [occupancyForm, setOccupancyForm] =
    useState<OccupancyForm>(emptyOccupancyForm);
  const [latestOccupancy, setLatestOccupancy] =
    useState<OccupancyRecord | null>(null);
  const [occupancyHistory, setOccupancyHistory] = useState<OccupancyRecord[]>(
    []
  );
  const [smartPredictions, setSmartPredictions] =
    useState<SmartPredictionResponse | null>(null);
  const [securityAlerts, setSecurityAlerts] = useState<SecurityAlert[]>([]);
  const [isLoadingBusinesses, setIsLoadingBusinesses] = useState(false);
  const [isLoadingOccupancy, setIsLoadingOccupancy] = useState(false);
  const [isSubmittingOccupancy, setIsSubmittingOccupancy] = useState(false);
  const [isSavingBusiness, setIsSavingBusiness] = useState(false);
  const [isDeletingBusiness, setIsDeletingBusiness] = useState(false);
  const [isConfirmingBusinessDelete, setIsConfirmingBusinessDelete] =
    useState(false);
  const [isRequestingBusinessLocation, setIsRequestingBusinessLocation] =
    useState(false);
  const [isSavingHours, setIsSavingHours] = useState(false);
  const [isSavingService, setIsSavingService] = useState(false);
  const [isSavingAlerts, setIsSavingAlerts] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [businessFormError, setBusinessFormError] = useState<string | null>(
    null
  );
  const [businessDeleteError, setBusinessDeleteError] = useState<string | null>(
    null
  );
  const [businessLocationMessage, setBusinessLocationMessage] = useState<
    string | null
  >(null);
  const [occupancyFormError, setOccupancyFormError] = useState<string | null>(
    null
  );
  const [hoursFormError, setHoursFormError] = useState<string | null>(null);
  const [serviceFormError, setServiceFormError] = useState<string | null>(
    null
  );
  const [alertFormError, setAlertFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!session || session.user.role !== "business_owner") {
      return;
    }

    let isActive = true;

    async function loadBusinesses() {
      setIsLoadingBusinesses(true);
      setErrorMessage(null);

      try {
        const ownerBusinesses = await getMyBusinesses();

        if (isActive) {
          setBusinesses(ownerBusinesses);
          setSelectedBusinessId((currentId) => {
            if (
              currentId !== null &&
              ownerBusinesses.some((business) => business.id === currentId)
            ) {
              return currentId;
            }

            return ownerBusinesses[0]?.id ?? null;
          });
        }
      } catch (error: unknown) {
        if (isActive) {
          setErrorMessage(
            error instanceof Error
              ? error.message
              : "We could not load your businesses."
          );
        }
      } finally {
        if (isActive) {
          setIsLoadingBusinesses(false);
        }
      }
    }

    void loadBusinesses();

    return () => {
      isActive = false;
    };
  }, [session]);

  useEffect(() => {
    if (!selectedBusinessId) {
      return;
    }

    const businessId = selectedBusinessId;
    const selectedBusiness = businesses.find(
      (business) => business.id === businessId
    );

    if (!selectedBusiness) {
      return;
    }

    const selectedBusinessForLoad = selectedBusiness;
    let isActive = true;

    async function loadOccupancy() {
      setIsLoadingOccupancy(true);
      setOccupancyFormError(null);

      try {
        const [
          latest,
          history,
          hours,
          businessServices,
          settings,
          predictions,
          alerts,
        ] =
          await Promise.all([
          getLatestOccupancy(businessId),
          getOccupancyHistory(businessId),
          getBusinessHours(businessId),
          getBusinessServices(businessId),
          getAlertSettings(businessId),
          getSmartPredictions(businessId),
          getSecurityAlerts(businessId),
        ]);

        if (isActive) {
          setLatestOccupancy(latest);
          setOccupancyHistory(history);
          setSmartPredictions(predictions);
          setSecurityAlerts(alerts);
          setHoursForm(
            hours.length > 0
              ? hours.map((entry) => ({
                  ...entry,
                  opens_at: normalizeTimeInput(entry.opens_at),
                  closes_at: normalizeTimeInput(entry.closes_at),
                }))
              : createDefaultHours()
          );
          setServices(businessServices);
          setAlertSettings({
            enabled: settings.enabled,
            afterHoursEnabled: settings.after_hours_enabled,
            occupancyThresholdPercent: String(
              settings.occupancy_threshold_percent
            ),
            gracePeriodMinutes: String(settings.grace_period_minutes),
            requiredConfirmedFrames: String(settings.required_confirmed_frames),
            emptyFramesToClear: String(settings.empty_frames_to_clear),
            smsEnabled: settings.sms_enabled,
          });
          setBusinessForm({
            name: selectedBusinessForLoad.name,
            category: selectedBusinessForLoad.category,
            description: selectedBusinessForLoad.description ?? "",
            address: selectedBusinessForLoad.address,
            capacity: String(selectedBusinessForLoad.capacity || ""),
            latitude: String(selectedBusinessForLoad.latitude ?? ""),
            longitude: String(selectedBusinessForLoad.longitude ?? ""),
            phone: selectedBusinessForLoad.phone ?? "",
          });
          setIsCustomCategory(
            !categories.some(
              (category) => category.name === selectedBusinessForLoad.category
            )
          );
          if (latest) {
            setOccupancyForm({
              peopleCount: String(latest.people_count),
              capacity: String(selectedBusinessForLoad.capacity || ""),
              crowdLevel: latest.crowd_level,
              estimatedWaitMinutes: String(
                latest.estimated_wait_minutes
              ),
            });
          }
        }
      } catch (error: unknown) {
        if (isActive) {
          setOccupancyFormError(
            error instanceof Error
              ? error.message
              : "We could not load occupancy data."
          );
        }
      } finally {
        if (isActive) {
          setIsLoadingOccupancy(false);
        }
      }
    }

    void loadOccupancy();

    return () => {
      isActive = false;
    };
  }, [businesses, selectedBusinessId]);

  function useCurrentBusinessLocation() {
    if (!("geolocation" in navigator)) {
      setBusinessLocationMessage(
        "This browser does not provide location access. Enter the business coordinates manually."
      );
      return;
    }

    setIsRequestingBusinessLocation(true);
    setBusinessLocationMessage(null);
    setBusinessFormError(null);

    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setBusinessForm((currentForm) => ({
          ...currentForm,
          latitude: coords.latitude.toFixed(6),
          longitude: coords.longitude.toFixed(6),
        }));
        setBusinessLocationMessage(
          "Location filled from your browser. Confirm it is the business location before saving."
        );
        setSmartPredictions(null);
        setIsRequestingBusinessLocation(false);
      },
      (error) => {
        setBusinessLocationMessage(
          error.code === error.PERMISSION_DENIED
            ? "Location permission was denied. Enter the business coordinates manually or allow location access in your browser."
            : error.code === error.TIMEOUT
              ? "The location request timed out. Try again or enter the business coordinates manually."
              : "We could not determine your location. Try again or enter the business coordinates manually."
        );
        setIsRequestingBusinessLocation(false);
      },
      {
        enableHighAccuracy: false,
        maximumAge: 300000,
        timeout: 10000,
      }
    );
  }

  async function handleCreateBusiness(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusinessFormError(null);

    const latitude = Number(businessForm.latitude.trim());
    const longitude = Number(businessForm.longitude.trim());
    const capacity = Number(businessForm.capacity.trim());

    if (
      !businessForm.name.trim() ||
      !businessForm.category.trim() ||
      !businessForm.address.trim() ||
      !Number.isInteger(capacity) ||
      capacity <= 0
    ) {
      setBusinessFormError(
        "Name, category, address, and a positive capacity are required."
      );
      return;
    }

    if (
      !Number.isFinite(latitude) ||
      latitude < -90 ||
      latitude > 90 ||
      !Number.isFinite(longitude) ||
      longitude < -180 ||
      longitude > 180
    ) {
      setBusinessFormError(
        "Enter a latitude from -90 to 90 and a longitude from -180 to 180."
      );
      return;
    }

    setIsSavingBusiness(true);

    try {
      const businessInput = {
        name: businessForm.name.trim(),
        category: businessForm.category.trim(),
        description: businessForm.description.trim() || null,
        address: businessForm.address.trim(),
        capacity,
        latitude,
        longitude,
        phone: businessForm.phone.trim() || null,
      };

      if (selectedBusinessId) {
        const updatedBusiness = await updateBusiness(
          selectedBusinessId,
          businessInput
        );
        setBusinesses((currentBusinesses) =>
          currentBusinesses.map((business) =>
            business.id === updatedBusiness.id
              ? updatedBusiness
              : business
          )
        );
      } else {
        const createdBusiness = await createBusiness(businessInput);
        setBusinesses((currentBusinesses) => [
          ...currentBusinesses,
          createdBusiness,
        ]);
        setLatestOccupancy(null);
        setOccupancyHistory([]);
        setSelectedBusinessId(createdBusiness.id);
      setSecurityAlerts([]);
      }
    } catch (error: unknown) {
      setBusinessFormError(
        error instanceof Error
          ? error.message
          : "We could not save this business."
      );
    } finally {
      setIsSavingBusiness(false);
    }
  }

  async function handleDeleteBusiness() {
    if (!selectedBusinessId) {
      return;
    }

    setIsDeletingBusiness(true);
    setBusinessDeleteError(null);

    try {
      await deleteBusiness(selectedBusinessId);
      const remainingBusinesses = businesses.filter(
        (business) => business.id !== selectedBusinessId
      );
      setBusinesses(remainingBusinesses);
      setSelectedBusinessId(remainingBusinesses[0]?.id ?? null);
      setBusinessForm(emptyBusinessForm);
      setHoursForm(createDefaultHours());
      setServices([]);
      setLatestOccupancy(null);
      setOccupancyHistory([]);
      setAlertSettings(defaultAlertSettings);
      setSecurityAlerts([]);
      setIsConfirmingBusinessDelete(false);
    } catch (error: unknown) {
      setBusinessDeleteError(
        error instanceof Error
          ? error.message
          : "We could not delete this business."
      );
    } finally {
      setIsDeletingBusiness(false);
    }
  }

  async function handleSubmitOccupancy(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOccupancyFormError(null);

    if (!selectedBusinessId) {
      setOccupancyFormError("Create or select a business first.");
      return;
    }

    const peopleCount = Number(occupancyForm.peopleCount);
    const capacity = Number(occupancyForm.capacity);
    const estimatedWaitMinutes = Number(
      occupancyForm.estimatedWaitMinutes
    );

    if (
      !Number.isInteger(peopleCount) ||
      peopleCount < 0 ||
      !Number.isInteger(capacity) ||
      capacity <= 0 ||
      peopleCount > capacity ||
      !Number.isInteger(estimatedWaitMinutes) ||
      estimatedWaitMinutes < 0
    ) {
      setOccupancyFormError(
        "Enter whole-number people, capacity, and wait values. People cannot exceed capacity."
      );
      return;
    }

    setIsSubmittingOccupancy(true);

    try {
      const record = await submitOccupancy(selectedBusinessId, {
        people_count: peopleCount,
        capacity,
        crowd_level: occupancyForm.crowdLevel,
        estimated_wait_minutes: estimatedWaitMinutes,
      });
      setLatestOccupancy(record);
      setOccupancyHistory((currentHistory) => [...currentHistory, record]);
    } catch (error: unknown) {
      setOccupancyFormError(
        error instanceof Error
          ? error.message
          : "We could not publish this occupancy update."
      );
    } finally {
      setIsSubmittingOccupancy(false);
    }
  }

  async function handleSaveHours(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setHoursFormError(null);

    if (!selectedBusinessId) {
      setHoursFormError("Create or select a business first.");
      return;
    }

    const hoursInput = hoursForm.map((entry) => ({
      day_of_week: entry.day_of_week,
      is_closed: entry.is_closed,
      opens_at: entry.is_closed ? null : entry.opens_at || null,
      closes_at: entry.is_closed ? null : entry.closes_at || null,
    }));

    if (
      hoursInput.some(
        (entry) =>
          !entry.is_closed && (!entry.opens_at || !entry.closes_at)
      )
    ) {
      setHoursFormError(
        "Enter opening and closing times for every day that is open."
      );
      return;
    }

    setIsSavingHours(true);

    try {
      const savedHours = await updateBusinessHours(
        selectedBusinessId,
        hoursInput
      );
      setHoursForm(
        savedHours.map((entry) => ({
          ...entry,
          opens_at: normalizeTimeInput(entry.opens_at),
          closes_at: normalizeTimeInput(entry.closes_at),
        }))
      );
    } catch (error: unknown) {
      setHoursFormError(
        error instanceof Error
          ? error.message
          : "We could not save opening hours."
      );
    } finally {
      setIsSavingHours(false);
    }
  }

  async function handleSaveService(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setServiceFormError(null);

    if (!selectedBusinessId) {
      setServiceFormError("Create or select a business first.");
      return;
    }

    const price = Number(serviceForm.price);
    const durationMinutes = serviceForm.durationMinutes.trim()
      ? Number(serviceForm.durationMinutes)
      : null;

    if (
      !serviceForm.name.trim() ||
      !Number.isFinite(price) ||
      price < 0 ||
      (durationMinutes !== null &&
        (!Number.isInteger(durationMinutes) || durationMinutes <= 0))
    ) {
      setServiceFormError(
        "Enter a service name, a non-negative price, and an optional positive duration."
      );
      return;
    }

    setIsSavingService(true);

    try {
      const serviceInput = {
        name: serviceForm.name.trim(),
        description: serviceForm.description.trim() || null,
        price,
        duration_minutes: durationMinutes,
      };
      const savedService = editingServiceId
        ? await updateBusinessService(
            selectedBusinessId,
            editingServiceId,
            serviceInput
          )
        : await createBusinessService(selectedBusinessId, serviceInput);

      setServices((currentServices) =>
        editingServiceId
          ? currentServices.map((service) =>
              service.id === savedService.id ? savedService : service
            )
          : [...currentServices, savedService]
      );
      setServiceForm(emptyServiceForm);
      setEditingServiceId(null);
    } catch (error: unknown) {
      setServiceFormError(
        error instanceof Error
          ? error.message
          : "We could not save this service."
      );
    } finally {
      setIsSavingService(false);
    }
  }

  async function handleDeleteService(serviceId: number) {
    if (!selectedBusinessId) {
      return;
    }

    setServiceFormError(null);

    try {
      await deleteBusinessService(selectedBusinessId, serviceId);
      setServices((currentServices) =>
        currentServices.filter((service) => service.id !== serviceId)
      );
      if (editingServiceId === serviceId) {
        setEditingServiceId(null);
        setServiceForm(emptyServiceForm);
      }
    } catch (error: unknown) {
      setServiceFormError(
        error instanceof Error
          ? error.message
          : "We could not delete this service."
      );
    }
  }

  async function handleSaveAlertSettings(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();
    setAlertFormError(null);

    if (!selectedBusinessId) {
      setAlertFormError("Create or select a business first.");
      return;
    }

    const occupancyThresholdPercent = Number(
      alertSettings.occupancyThresholdPercent
    );

    if (
      !Number.isInteger(occupancyThresholdPercent) ||
      occupancyThresholdPercent < 1 ||
      occupancyThresholdPercent > 100
    ) {
      setAlertFormError("Use an occupancy threshold from 1 to 100.");
      return;
    }

    const gracePeriodMinutes = Number(alertSettings.gracePeriodMinutes);
    const requiredConfirmedFrames = Number(
      alertSettings.requiredConfirmedFrames
    );
    const emptyFramesToClear = Number(alertSettings.emptyFramesToClear);
    if (
      !Number.isInteger(gracePeriodMinutes) ||
      gracePeriodMinutes < 0 ||
      gracePeriodMinutes > 180
    ) {
      setAlertFormError("Use a grace period from 0 to 180 minutes.");
      return;
    }
    if (
      !Number.isInteger(requiredConfirmedFrames) ||
      requiredConfirmedFrames < 1 ||
      requiredConfirmedFrames > 300
    ) {
      setAlertFormError("Use 1 to 300 confirming frames.");
      return;
    }
    if (
      !Number.isInteger(emptyFramesToClear) ||
      emptyFramesToClear < 1 ||
      emptyFramesToClear > 30
    ) {
      setAlertFormError("Use 1 to 30 empty frames to clear an event.");
      return;
    }

    setIsSavingAlerts(true);

    try {
      const savedSettings = await updateAlertSettings(selectedBusinessId, {
        enabled: alertSettings.enabled,
        after_hours_enabled: alertSettings.afterHoursEnabled,
        occupancy_threshold_percent: occupancyThresholdPercent,
        grace_period_minutes: gracePeriodMinutes,
        required_confirmed_frames: requiredConfirmedFrames,
        empty_frames_to_clear: emptyFramesToClear,
        sms_enabled: alertSettings.smsEnabled,
      });
      setAlertSettings({
        enabled: savedSettings.enabled,
        afterHoursEnabled: savedSettings.after_hours_enabled,
        occupancyThresholdPercent: String(
          savedSettings.occupancy_threshold_percent
        ),
        gracePeriodMinutes: String(savedSettings.grace_period_minutes),
        requiredConfirmedFrames: String(savedSettings.required_confirmed_frames),
        emptyFramesToClear: String(savedSettings.empty_frames_to_clear),
        smsEnabled: savedSettings.sms_enabled,
      });
    } catch (error: unknown) {
      setAlertFormError(
        error instanceof Error
          ? error.message
          : "We could not save alert settings."
      );
    } finally {
      setIsSavingAlerts(false);
    }
  }

  function startNewBusiness() {
    setSelectedBusinessId(null);
    setBusinessForm(emptyBusinessForm);
    setIsCustomCategory(false);
    setHoursForm(createDefaultHours());
    setServices([]);
    setSecurityAlerts([]);
    setServiceForm(emptyServiceForm);
    setEditingServiceId(null);
    setAlertSettings(defaultAlertSettings);
    setLatestOccupancy(null);
    setOccupancyHistory([]);
    setBusinessFormError(null);
    setBusinessDeleteError(null);
    setIsConfirmingBusinessDelete(false);
  }

  if (!session) {
    return (
      <div className="min-h-screen bg-brand-50">
        <Header title="Krowdly Owner Portal" />
        <main className="mx-auto max-w-xl px-4 py-20 text-center">
          <Card>
            <h1 className="text-2xl font-bold text-brand-800">
              Owner sign-in required
            </h1>
            <p className="mt-2 text-sm text-brand-500">
              Sign in or register as a business owner to set up a location.
            </p>
            <Link
              href="/auth"
              className="mt-6 inline-block rounded-md bg-brand-600 px-4 py-2 text-sm text-white"
            >
              Continue to sign in
            </Link>
          </Card>
        </main>
        <Footer />
      </div>
    );
  }

  if (session.user.role !== "business_owner") {
    return (
      <div className="min-h-screen bg-brand-50">
        <Header title="Krowdly Owner Portal" />
        <main className="mx-auto max-w-xl px-4 py-20 text-center">
          <Card>
            <h1 className="text-2xl font-bold text-brand-800">
              Business owner account required
            </h1>
            <p className="mt-2 text-sm text-brand-500">
              This area is only available to registered business owners.
            </p>
            <Link
              href="/dashboard"
              className="mt-6 inline-block rounded-md border border-brand-600 px-4 py-2 text-sm text-brand-600"
            >
              Explore businesses
            </Link>
          </Card>
        </main>
        <Footer />
      </div>
    );
  }

  const selectedBusiness = businesses.find(
    (business) => business.id === selectedBusinessId
  );
  const occupancyPercentage = latestOccupancy
    ? Math.round(
        (latestOccupancy.people_count / latestOccupancy.capacity) * 100
      )
    : null;

  return (
    <div className="min-h-screen bg-brand-50">
      <Header title="Krowdly · Business View" />

      <main className="mx-auto max-w-7xl px-4 py-12">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-brand-800">
            Owner Dashboard
          </h1>
          <p className="mt-1 text-sm text-brand-500">
            Register your location and publish the latest occupancy for customers.
          </p>
        </div>

        {errorMessage && (
          <p className="mb-6 text-sm text-red-700" role="alert">
            {errorMessage}
          </p>
        )}

        <section className="mb-8 grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
          <Card>
            <h2 className="mb-4 text-lg font-semibold">Your businesses</h2>

            {isLoadingBusinesses ? (
              <p className="text-sm text-brand-500">Loading businesses...</p>
            ) : businesses.length === 0 ? (
              <p className="text-sm text-brand-500">
                You have not registered a business yet.
              </p>
            ) : (
              <div className="space-y-2">
                {businesses.map((business) => (
                  <button
                    key={business.id}
                    type="button"
                    onClick={() => {
                      setLatestOccupancy(null);
                      setOccupancyHistory([]);
                      setSelectedBusinessId(business.id);
                    }}
                    className={
                      "w-full rounded-md border px-3 py-3 text-left text-sm " +
                      (selectedBusinessId === business.id
                        ? "border-brand-600 bg-brand-50 text-brand-700"
                        : "border-gray-200 text-brand-600")
                    }
                  >
                    <span className="block font-medium">{business.name}</span>
                    <span className="block text-xs text-brand-500">
                      {business.category} · {business.address}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="mb-4 text-lg font-semibold">
              {selectedBusiness
                ? "Managing " + selectedBusiness.name
                : "Business setup"}
            </h2>

            {selectedBusiness ? (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:grid-cols-5">
                <div>
                  <p className="text-2xl font-bold text-brand-800">
                    {latestOccupancy?.people_count ?? "—"}
                  </p>
                  <p className="text-xs text-brand-500">People reported</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-orange-600">
                    {occupancyPercentage === null
                      ? "—"
                      : String(occupancyPercentage) + "%"}
                  </p>
                  <p className="text-xs text-brand-500">Capacity used</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-brand-600">
                    {latestOccupancy?.crowd_level ?? "—"}
                  </p>
                  <p className="text-xs text-brand-500">Crowd level</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-brand-600">
                    {latestOccupancy?.source === "ai_video"
                      ? Math.round(latestOccupancy.confidence_score * 100) + "%"
                      : latestOccupancy
                        ? "Manual"
                        : "—"}
                  </p>
                  <p className="text-xs text-brand-500">AI confidence</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-brand-600">
                    {latestOccupancy
                      ? latestOccupancy.source === "ai_video"
                        ? latestOccupancy.camera_health
                        : "Manual"
                      : "—"}
                  </p>
                  <p className="text-xs text-brand-500">Camera health</p>
                </div>
              </div>
            ) : (
              <p className="text-sm text-brand-500">
                Complete the registration form below to create your first business.
              </p>
            )}
          </Card>
        </section>

        <section className="mb-8 grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-lg font-semibold">
                {selectedBusiness
                  ? "Edit business profile"
                  : "Register a business"}
              </h2>
              {selectedBusiness && !isConfirmingBusinessDelete && (
                <div className="flex flex-wrap gap-2">
                  <Button variant="ghost" size="sm" onClick={startNewBusiness}>
                    Register another
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    className="text-red-700 hover:bg-red-50"
                    onClick={() => {
                      setBusinessDeleteError(null);
                      setIsConfirmingBusinessDelete(true);
                    }}
                  >
                    Delete business
                  </Button>
                </div>
              )}
            </div>

            {isConfirmingBusinessDelete && selectedBusiness && (
              <div className="mb-4 rounded-md border border-red-200 bg-red-50 p-3">
                <p className="text-sm text-red-800">
                  Delete <strong>{selectedBusiness.name}</strong> permanently?
                  This also removes its services, hours, occupancy history, and
                  security records.
                </p>
                {businessDeleteError && (
                  <p className="mt-2 text-sm text-red-700" role="alert">
                    {businessDeleteError}
                  </p>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button
                    type="button"
                    className="bg-red-700 hover:bg-red-600"
                    onClick={handleDeleteBusiness}
                    disabled={isDeletingBusiness}
                  >
                    {isDeletingBusiness ? "Deleting..." : "Confirm delete"}
                  </Button>
                  <Button
                    type="button"
                    variant="ghost"
                    onClick={() => setIsConfirmingBusinessDelete(false)}
                    disabled={isDeletingBusiness}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            <p className="mb-4 text-sm text-brand-500">
              Real coordinates are required so customers can find this business
              in nearby searches.
            </p>

            <form onSubmit={handleCreateBusiness} className="space-y-3">
              <label className="block text-sm text-brand-700">
                Business name
                <input
                  required
                  value={businessForm.name}
                  onChange={(event) =>
                    setBusinessForm({
                      ...businessForm,
                      name: event.target.value,
                    })
                  }
                  className={inputClassName}
                />
              </label>

              <label className="block text-sm text-brand-700">
                Category
                <select
                  required
                  value={isCustomCategory ? "__custom__" : businessForm.category}
                  onChange={(event) => {
                    const value = event.target.value;
                    const custom = value === "__custom__";
                    setIsCustomCategory(custom);
                    setBusinessForm({
                      ...businessForm,
                      category: custom ? "" : value,
                    });
                  }}
                  className={inputClassName}
                >
                  <option value="">Select a category</option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.name}>
                      {category.name}
                    </option>
                  ))}
                  <option value="__custom__">Other (enter your own)</option>
                </select>
              </label>

              {isCustomCategory && (
                <label className="block text-sm text-brand-700">
                  Custom category
                  <input
                    required
                    maxLength={50}
                    value={businessForm.category}
                    onChange={(event) =>
                      setBusinessForm({
                        ...businessForm,
                        category: event.target.value,
                      })
                    }
                    placeholder="e.g. Garage, Pharmacy, Pet care"
                    className={inputClassName}
                  />
                  <span className="mt-1 block text-xs text-brand-500">
                    Customers will be able to filter by this category.
                  </span>
                </label>
              )}

              <label className="block text-sm text-brand-700">
                Address
                <input
                  required
                  value={businessForm.address}
                  onChange={(event) =>
                    setBusinessForm({
                      ...businessForm,
                      address: event.target.value,
                    })
                  }
                  className={inputClassName}
                />
              </label>

              <label className="block text-sm text-brand-700">
                Business capacity
                <input
                  required
                  type="number"
                  min={1}
                  step={1}
                  value={businessForm.capacity}
                  onChange={(event) =>
                    setBusinessForm({
                      ...businessForm,
                      capacity: event.target.value,
                    })
                  }
                  className={inputClassName}
                />
              </label>

              <div className="grid grid-cols-2 gap-3">
                <label className="block text-sm text-brand-700">
                  Latitude
                  <input
                    required
                    type="number"
                    step="any"
                    value={businessForm.latitude}
                    onChange={(event) =>
                      setBusinessForm({
                        ...businessForm,
                        latitude: event.target.value,
                      })
                    }
                    className={inputClassName}
                  />
                </label>
                <label className="block text-sm text-brand-700">
                  Longitude
                  <input
                    required
                    type="number"
                    step="any"
                    value={businessForm.longitude}
                    onChange={(event) =>
                      setBusinessForm({
                        ...businessForm,
                        longitude: event.target.value,
                      })
                    }
                    className={inputClassName}
                  />
                </label>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <Button
                  type="button"
                  variant="outline"
                  onClick={useCurrentBusinessLocation}
                  disabled={isRequestingBusinessLocation}
                >
                  {isRequestingBusinessLocation
                    ? "Requesting location..."
                    : "Use my current location"}
                </Button>
                {businessLocationMessage && (
                  <p className="text-sm text-brand-500" role="status">
                    {businessLocationMessage}
                  </p>
                )}
              </div>

              <label className="block text-sm text-brand-700">
                Phone (optional)
                <input
                  type="tel"
                  value={businessForm.phone}
                  onChange={(event) =>
                    setBusinessForm({
                      ...businessForm,
                      phone: event.target.value,
                    })
                  }
                  className={inputClassName}
                />
              </label>

              <label className="block text-sm text-brand-700">
                Description (optional)
                <textarea
                  value={businessForm.description}
                  onChange={(event) =>
                    setBusinessForm({
                      ...businessForm,
                      description: event.target.value,
                    })
                  }
                  className={inputClassName}
                  rows={3}
                />
              </label>

              {businessFormError && (
                <p className="text-sm text-red-700" role="alert">
                  {businessFormError}
                </p>
              )}

              <Button type="submit" disabled={isSavingBusiness}>
                {isSavingBusiness
                  ? "Saving..."
                  : selectedBusiness
                    ? "Save business profile"
                    : "Register business"}
              </Button>
            </form>
          </Card>

          <Card>
            <h2 className="mb-4 text-lg font-semibold">Opening hours</h2>
            <form onSubmit={handleSaveHours} className="space-y-3">
              {hoursForm.map((entry) => (
                <div
                  key={entry.day_of_week}
                  className="rounded-md border border-border p-3"
                >
                  <div className="mb-2 flex items-center justify-between gap-3">
                    <span className="text-sm font-medium text-brand-700">
                      {dayNames[entry.day_of_week]}
                    </span>
                    <label className="flex items-center gap-2 text-xs text-brand-500">
                      <input
                        type="checkbox"
                        checked={entry.is_closed}
                        onChange={(event) =>
                          setHoursForm((currentHours) =>
                            currentHours.map((currentEntry) =>
                              currentEntry.day_of_week === entry.day_of_week
                                ? {
                                    ...currentEntry,
                                    is_closed: event.target.checked,
                                  }
                                : currentEntry
                            )
                          )
                        }
                      />
                      Closed
                    </label>
                  </div>
                  {!entry.is_closed && (
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        type="time"
                        value={entry.opens_at ?? ""}
                        onChange={(event) =>
                          setHoursForm((currentHours) =>
                            currentHours.map((currentEntry) =>
                              currentEntry.day_of_week === entry.day_of_week
                                ? {
                                    ...currentEntry,
                                    opens_at: event.target.value,
                                  }
                                : currentEntry
                            )
                          )
                        }
                        className="rounded-md border border-gray-300 px-2 py-2 text-sm"
                        aria-label={dayNames[entry.day_of_week] + " opening time"}
                      />
                      <input
                        type="time"
                        value={entry.closes_at ?? ""}
                        onChange={(event) =>
                          setHoursForm((currentHours) =>
                            currentHours.map((currentEntry) =>
                              currentEntry.day_of_week === entry.day_of_week
                                ? {
                                    ...currentEntry,
                                    closes_at: event.target.value,
                                  }
                                : currentEntry
                            )
                          )
                        }
                        className="rounded-md border border-gray-300 px-2 py-2 text-sm"
                        aria-label={dayNames[entry.day_of_week] + " closing time"}
                      />
                    </div>
                  )}
                </div>
              ))}

              {hoursFormError && (
                <p className="text-sm text-red-700" role="alert">
                  {hoursFormError}
                </p>
              )}

              <Button type="submit" disabled={isSavingHours || !selectedBusiness}>
                {isSavingHours ? "Saving hours..." : "Save opening hours"}
              </Button>
            </form>
          </Card>

          <Card>
            <h2 className="mb-4 text-lg font-semibold">
              Publish occupancy
            </h2>
            <p className="mb-4 text-sm text-brand-500">
              Owners can publish a current snapshot. Customers will see the latest
              saved record in nearby results.
            </p>

            {selectedBusiness ? (
              <form onSubmit={handleSubmitOccupancy} className="space-y-3">
                <label className="block text-sm text-brand-700">
                  People count
                  <input
                    required
                    type="number"
                    min={0}
                    step={1}
                    value={occupancyForm.peopleCount}
                    onChange={(event) =>
                      setOccupancyForm({
                        ...occupancyForm,
                        peopleCount: event.target.value,
                      })
                    }
                    className={inputClassName}
                  />
                </label>

                <label className="block text-sm text-brand-700">
                  Capacity
                  <input
                    required
                    type="number"
                    min={1}
                    step={1}
                    value={occupancyForm.capacity}
                    onChange={(event) =>
                      setOccupancyForm({
                        ...occupancyForm,
                        capacity: event.target.value,
                      })
                    }
                    className={inputClassName}
                  />
                </label>

                <label className="block text-sm text-brand-700">
                  Estimated wait (minutes)
                  <input
                    required
                    type="number"
                    min={0}
                    step={1}
                    value={occupancyForm.estimatedWaitMinutes}
                    onChange={(event) =>
                      setOccupancyForm({
                        ...occupancyForm,
                        estimatedWaitMinutes: event.target.value,
                      })
                    }
                    className={inputClassName}
                  />
                </label>

                <label className="block text-sm text-brand-700">
                  Crowd level
                  <select
                    value={occupancyForm.crowdLevel}
                    onChange={(event) =>
                      setOccupancyForm({
                        ...occupancyForm,
                        crowdLevel: event.target.value,
                      })
                    }
                    className={inputClassName}
                  >
                    <option>Low</option>
                    <option>Moderate</option>
                    <option>Busy</option>
                    <option>Very Busy</option>
                  </select>
                </label>

                {occupancyFormError && (
                  <p className="text-sm text-red-700" role="alert">
                    {occupancyFormError}
                  </p>
                )}

                <Button type="submit" disabled={isSubmittingOccupancy}>
                  {isSubmittingOccupancy
                    ? "Publishing..."
                    : "Publish occupancy"}
                </Button>
              </form>
            ) : (
              <p className="text-sm text-brand-500">
                Register a business before publishing occupancy.
              </p>
            )}
          </Card>
        </section>

        <CameraSetupCard
          businessId={selectedBusinessId}
          businessName={selectedBusiness?.name}
        />

        <WaitingTimeSettingsCard
          businessId={selectedBusinessId}
          businessName={selectedBusiness?.name}
          category={selectedBusiness?.category}
        />

        <section className="mb-8">
          <SmartPredictionPanel predictions={smartPredictions} />
        </section>

        <section className="mb-8">
          <Card>
            <h2 className="mb-4 text-lg font-semibold">Occupancy history</h2>
            {isLoadingOccupancy ? (
              <p className="text-sm text-brand-500">
                Loading occupancy history...
              </p>
            ) : occupancyHistory.length > 0 ? (
              <HistoricalChart
                data={occupancyHistory.map((record) => record.people_count)}
              />
            ) : (
              <p className="text-sm text-brand-500">
                No occupancy records have been published for this business yet.
              </p>
            )}
          </Card>
        </section>

        <section className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <Card>
            <h2 className="mb-3 text-lg font-semibold">
              Services and pricing
            </h2>
            {selectedBusiness ? (
              <>
                <form onSubmit={handleSaveService} className="space-y-3">
                  <label className="block text-sm text-brand-700">
                    Service name
                    <input
                      required
                      value={serviceForm.name}
                      onChange={(event) =>
                        setServiceForm({
                          ...serviceForm,
                          name: event.target.value,
                        })
                      }
                      className={inputClassName}
                    />
                  </label>
                  <label className="block text-sm text-brand-700">
                    Description
                    <input
                      value={serviceForm.description}
                      onChange={(event) =>
                        setServiceForm({
                          ...serviceForm,
                          description: event.target.value,
                        })
                      }
                      className={inputClassName}
                    />
                  </label>
                  <div className="grid grid-cols-2 gap-3">
                    <label className="block text-sm text-brand-700">
                      Price
                      <input
                        required
                        type="number"
                        min={0}
                        step="0.01"
                        value={serviceForm.price}
                        onChange={(event) =>
                          setServiceForm({
                            ...serviceForm,
                            price: event.target.value,
                          })
                        }
                        className={inputClassName}
                      />
                    </label>
                    <label className="block text-sm text-brand-700">
                      Duration (minutes)
                      <input
                        type="number"
                        min={1}
                        step={1}
                        value={serviceForm.durationMinutes}
                        onChange={(event) =>
                          setServiceForm({
                            ...serviceForm,
                            durationMinutes: event.target.value,
                          })
                        }
                        className={inputClassName}
                      />
                    </label>
                  </div>
                  {serviceFormError && (
                    <p className="text-sm text-red-700" role="alert">
                      {serviceFormError}
                    </p>
                  )}
                  <div className="flex flex-wrap gap-2">
                    <Button type="submit" disabled={isSavingService}>
                      {isSavingService
                        ? "Saving..."
                        : editingServiceId
                          ? "Save service"
                          : "Add service"}
                    </Button>
                    {editingServiceId && (
                      <Button
                        type="button"
                        variant="ghost"
                        onClick={() => {
                          setEditingServiceId(null);
                          setServiceForm(emptyServiceForm);
                        }}
                      >
                        Cancel edit
                      </Button>
                    )}
                  </div>
                </form>

                <div className="mt-6 space-y-2">
                  {services.length === 0 ? (
                    <p className="text-sm text-brand-500">
                      No services added yet.
                    </p>
                  ) : (
                    services.map((service) => (
                      <div
                        key={service.id}
                        className="flex items-center justify-between gap-3 rounded-md border border-border p-3"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-sm font-medium text-brand-800">
                            {service.name}
                          </p>
                          <p className="text-xs text-brand-500">
                            {service.price.toFixed(2)}
                            {service.duration_minutes
                              ? " · " + service.duration_minutes + " min"
                              : ""}
                          </p>
                        </div>
                        <div className="flex shrink-0 gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              setEditingServiceId(service.id);
                              setServiceForm({
                                name: service.name,
                                description: service.description ?? "",
                                price: String(service.price),
                                durationMinutes: service.duration_minutes
                                  ? String(service.duration_minutes)
                                  : "",
                              });
                            }}
                          >
                            Edit
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="ghost"
                            onClick={() => handleDeleteService(service.id)}
                          >
                            Delete
                          </Button>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </>
            ) : (
              <p className="text-sm text-brand-500">
                Register a business before adding services.
              </p>
            )}
          </Card>

          <Card>
            <h2 className="mb-3 text-lg font-semibold">
              Security alert settings
            </h2>
            <p className="mb-4 text-sm text-brand-500">
              Save the thresholds that security monitoring should use for this
              business.
            </p>
            {selectedBusiness ? (
              <form onSubmit={handleSaveAlertSettings} className="space-y-4">
                <label className="flex items-center gap-2 text-sm text-brand-700">
                  <input
                    type="checkbox"
                    checked={alertSettings.enabled}
                    onChange={(event) =>
                      setAlertSettings({
                        ...alertSettings,
                        enabled: event.target.checked,
                      })
                    }
                  />
                  Enable security alerts
                </label>
                <label className="flex items-center gap-2 text-sm text-brand-700">
                  <input
                    type="checkbox"
                    checked={alertSettings.afterHoursEnabled}
                    onChange={(event) =>
                      setAlertSettings({
                        ...alertSettings,
                        afterHoursEnabled: event.target.checked,
                      })
                    }
                  />
                  Monitor after-hours activity
                </label>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="block text-sm text-brand-700">
                    Occupancy threshold (%)
                    <input
                      required
                      type="number"
                      min={1}
                      max={100}
                      step={1}
                      value={alertSettings.occupancyThresholdPercent}
                      onChange={(event) =>
                        setAlertSettings({
                          ...alertSettings,
                          occupancyThresholdPercent: event.target.value,
                        })
                      }
                      className={inputClassName}
                    />
                  </label>
                  <label className="block text-sm text-brand-700">
                    Grace period (minutes)
                    <input
                      required
                      type="number"
                      min={0}
                      max={180}
                      value={alertSettings.gracePeriodMinutes}
                      onChange={(event) => setAlertSettings({ ...alertSettings, gracePeriodMinutes: event.target.value })}
                      className={inputClassName}
                    />
                  </label>
                  <label className="block text-sm text-brand-700">
                    Confirming frames
                    <input
                      required
                      type="number"
                      min={1}
                      max={300}
                      value={alertSettings.requiredConfirmedFrames}
                      onChange={(event) => setAlertSettings({ ...alertSettings, requiredConfirmedFrames: event.target.value })}
                      className={inputClassName}
                    />
                  </label>
                  <label className="block text-sm text-brand-700">
                    Empty frames to clear event
                    <input
                      required
                      type="number"
                      min={1}
                      max={30}
                      value={alertSettings.emptyFramesToClear}
                      onChange={(event) => setAlertSettings({ ...alertSettings, emptyFramesToClear: event.target.value })}
                      className={inputClassName}
                    />
                  </label>
                </div>
                <label className="flex items-center gap-2 text-sm text-brand-700">
                  <input
                    type="checkbox"
                    checked={alertSettings.smsEnabled}
                    onChange={(event) => setAlertSettings({ ...alertSettings, smsEnabled: event.target.checked })}
                  />
                  Enable SMS notifications (requires a verified owner phone)
                </label>
                {alertFormError && (
                  <p className="text-sm text-red-700" role="alert">
                    {alertFormError}
                  </p>
                )}
                <Button type="submit" disabled={isSavingAlerts}>
                  {isSavingAlerts ? "Saving..." : "Save alert settings"}
                </Button>
              </form>
            ) : (
              <p className="text-sm text-brand-500">
                Register a business before configuring alerts.
              </p>
            )}
          </Card>

          {selectedBusiness && (
            <SecurityScheduleCard businessId={selectedBusiness.id} />
          )}

          <PhoneVerificationCard />

          <Card>
            <h2 className="mb-2 text-lg font-semibold">Recent security alerts</h2>
            <p className="mb-4 text-sm text-brand-500">
              Alert records show whether delivery was provider-confirmed, demo-only, or unavailable.
            </p>
            {selectedBusiness ? (
              securityAlerts.length === 0 ? (
                <p className="text-sm text-brand-500">No security alerts recorded.</p>
              ) : (
                <div className="space-y-3">
                  {securityAlerts.slice(0, 8).map((alert) => (
                    <div key={alert.id} className="rounded-lg border border-border bg-brand-50 p-3 text-sm">
                      <p className="font-medium text-brand-900">{alert.message}</p>
                      <p className="mt-1 text-brand-600">
                        Notification: {alert.notification_status === "sent" ? "SMS provider confirmed" : alert.notification_status}
                        {alert.notification_error ? ` · ${alert.notification_error}` : ""}
                      </p>
                    </div>
                  ))}
                </div>
              )
            ) : (
              <p className="text-sm text-brand-500">Register a business before viewing alerts.</p>
            )}
          </Card>
        </section>

        <section className="mb-8">
          <DeleteAccountCard accountType="business_owner" />
        </section>
      </main>

      <Footer />
    </div>
  );
}
