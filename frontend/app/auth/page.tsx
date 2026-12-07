"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Header } from "../../components/layout/header";
import { Footer } from "../../components/layout/footer";
import { Card } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import {
  loginUser,
  requestPasswordReset,
  resetPassword,
  registerUser,
  saveSession,
  type UserRole,
} from "../../lib/auth";

type AuthMode = "login" | "register" | "forgot";
type ForgotStep = "request" | "reset";

export default function AuthPage() {
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>("login");
  const [forgotStep, setForgotStep] = useState<ForgotStep>("request");
  const [role, setRole] = useState<UserRole>("customer");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);

    if (mode === "forgot") {
      setIsSubmitting(true);
      try {
        if (forgotStep === "request") {
          const response = await requestPasswordReset(email);
          setForgotStep("reset");
          setSuccessMessage(response.message);
        } else {
          if (password !== confirmPassword) {
            setErrorMessage("Passwords do not match.");
            return;
          }
          const response = await resetPassword(email, otp, password);
          setMode("login");
          setForgotStep("request");
          setOtp("");
          setPassword("");
          setConfirmPassword("");
          setSuccessMessage(response.message);
        }
      } catch (error: unknown) {
        setErrorMessage(
          error instanceof Error
            ? error.message
            : "We could not complete that request."
        );
      } finally {
        setIsSubmitting(false);
      }
      return;
    }

    if (mode === "register" && password !== confirmPassword) {
      setErrorMessage("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);

    try {
      if (mode === "register") {
        await registerUser(role, email, password);
      }

      const session = await loginUser(email, password);
      saveSession(session);
      router.push(
        session.user.role === "business_owner"
          ? "/owner/dashboard"
          : "/dashboard"
      );
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "We could not complete that request."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  const isRegistering = mode === "register";
  const isForgotPassword = mode === "forgot";

  return (
    <div className="min-h-screen bg-brand-50">
      <Header title="Krowdly" />

      <main className="mx-auto max-w-md px-4 py-12">
        <Card>
          <div className="mb-6 flex gap-2 border-b border-border pb-4">
            <Button
              variant={mode === "login" ? "default" : "outline"}
              size="sm"
              onClick={() => {
                setMode("login");
                setErrorMessage(null);
                setSuccessMessage(null);
              }}
            >
              Sign in
            </Button>
            <Button
              variant={mode === "register" ? "default" : "outline"}
              size="sm"
              onClick={() => {
                setMode("register");
                setErrorMessage(null);
                setSuccessMessage(null);
              }}
            >
              Register
            </Button>
          </div>

          <h1 className="mb-2 text-2xl font-bold text-brand-800">
            {isForgotPassword
              ? forgotStep === "request"
                ? "Reset your password"
                : "Create a new password"
              : isRegistering
                ? "Create your Krowdly account"
                : "Welcome back"}
          </h1>
          <p className="mb-6 text-sm text-brand-500">
            {isForgotPassword
              ? "We will send a one-time code to your email address."
              : isRegistering
              ? "Choose a customer account to explore, or a business owner account to publish a location."
              : "Sign in to manage your business or explore nearby locations."}
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {isRegistering && (
              <fieldset>
                <legend className="mb-2 text-sm font-medium text-brand-700">
                  Account type
                </legend>
                <div className="grid grid-cols-2 gap-2">
                  {(["customer", "business_owner"] as const).map(
                    (accountRole) => (
                      <button
                        key={accountRole}
                        type="button"
                        onClick={() => setRole(accountRole)}
                        className={
                          "rounded-md border px-3 py-2 text-sm transition-colors " +
                          (role === accountRole
                            ? "border-brand-600 bg-brand-50 text-brand-700"
                            : "border-gray-300 text-brand-500")
                        }
                      >
                        {accountRole === "business_owner"
                          ? "Business owner"
                          : "Customer"}
                      </button>
                    )
                  )}
                </div>
              </fieldset>
            )}

            <label className="block text-sm font-medium text-brand-700">
              Email
              <input
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 font-normal outline-none focus:border-brand-600"
              />
            </label>

            {!isForgotPassword || forgotStep === "reset" ? (
            <label className="block text-sm font-medium text-brand-700">
              Password
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 font-normal outline-none focus:border-brand-600"
              />
            </label>
            ) : null}

            {isForgotPassword && forgotStep === "reset" && (
              <label className="block text-sm font-medium text-brand-700">
                One-time code
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="[0-9]{6}"
                  maxLength={6}
                  required
                  value={otp}
                  onChange={(event) =>
                    setOtp(event.target.value.replace(/\D/g, ""))
                  }
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 font-normal tracking-[0.3em] outline-none focus:border-brand-600"
                />
              </label>
            )}

            {(isRegistering || (isForgotPassword && forgotStep === "reset")) && (
              <label className="block text-sm font-medium text-brand-700">
                Confirm password
                <input
                  type="password"
                  required
                  minLength={8}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  className="mt-1 w-full rounded-md border border-gray-300 px-3 py-2 font-normal outline-none focus:border-brand-600"
                />
              </label>
            )}

            {errorMessage && (
              <p className="text-sm text-red-700" role="alert">
                {errorMessage}
              </p>
            )}

            {successMessage && (
              <p className="text-sm text-emerald-700" role="status">
                {successMessage}
              </p>
            )}

            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting
                ? "Please wait..."
                : isForgotPassword
                  ? forgotStep === "request"
                    ? "Send OTP"
                    : "Reset password"
                  : isRegistering
                    ? "Create account"
                    : "Sign in"}
            </Button>
          </form>

          {mode === "login" && (
            <button
              type="button"
              onClick={() => {
                setMode("forgot");
                setForgotStep("request");
                setErrorMessage(null);
                setSuccessMessage(null);
              }}
              className="mt-4 block w-full text-center text-sm text-brand-700 underline"
            >
              Forgot password?
            </button>
          )}

          {isForgotPassword && (
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setForgotStep("request");
                setErrorMessage(null);
                setSuccessMessage(null);
              }}
              className="mt-4 block w-full text-center text-sm text-brand-700 underline"
            >
              Back to sign in
            </button>
          )}

          <p className="mt-6 text-center text-xs text-brand-500">
            You can also explore nearby businesses without signing in.{" "}
            <Link href="/dashboard" className="text-brand-700 underline">
              Continue as a visitor
            </Link>
          </p>
        </Card>
      </main>

      <Footer />
    </div>
  );
}
