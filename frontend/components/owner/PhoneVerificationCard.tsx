"use client";

import { useState } from "react";
import { Button } from "../ui/button";
import { Card } from "../ui/card";
import { requestPhoneVerification, verifyOwnerPhone } from "../../lib/businesses";

const inputClassName =
  "mt-1 w-full rounded-md border border-border bg-white px-3 py-2 text-sm text-brand-900";

export function PhoneVerificationCard() {
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [demoCode, setDemoCode] = useState<string | null>(null);
  const [requested, setRequested] = useState(false);
  const [saving, setSaving] = useState(false);

  async function requestCode() {
    setSaving(true);
    setError(null);
    setMessage(null);
    setDemoCode(null);
    try {
      const response = await requestPhoneVerification(phone);
      setRequested(true);
      setMessage(response.message);
      setDemoCode(response.demo_code);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not request a verification code.");
    } finally {
      setSaving(false);
    }
  }

  async function verifyCode() {
    setSaving(true);
    setError(null);
    try {
      await verifyOwnerPhone(otp);
      setMessage("Owner phone verified. Provider-confirmed security SMS can now be delivered.");
      setDemoCode(null);
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Could not verify the phone.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <h2 className="mb-2 text-lg font-semibold">Owner SMS phone</h2>
      <p className="mb-4 text-sm text-brand-500">
        Verify the owner number that should receive after-hours alerts. No footage or screenshots are sent.
      </p>
      <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
        <label className="text-sm text-brand-700">
          Phone number
          <input className={inputClassName} value={phone} onChange={(event) => setPhone(event.target.value)} placeholder="+15551234567" />
        </label>
        <Button type="button" className="self-end" disabled={saving || phone.length < 7} onClick={requestCode}>Send verification code</Button>
      </div>
      {requested && (
        <div className="mt-4 flex gap-3 sm:items-end">
          <label className="text-sm text-brand-700">
            Verification code
            <input className={inputClassName} value={otp} onChange={(event) => setOtp(event.target.value)} inputMode="numeric" maxLength={6} />
          </label>
          <Button type="button" disabled={saving || otp.length !== 6} onClick={verifyCode}>Verify phone</Button>
        </div>
      )}
      {message && <p className="mt-3 text-sm text-brand-700" role="status">{message}</p>}
      {demoCode && <p className="mt-2 text-sm font-medium text-amber-700">Demo verification code (no SMS sent): {demoCode}</p>}
      {error && <p className="mt-3 text-sm text-red-700" role="alert">{error}</p>}
    </Card>
  );
}
