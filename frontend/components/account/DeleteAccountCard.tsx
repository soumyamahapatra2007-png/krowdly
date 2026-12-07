"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { clearSession, deleteAccount } from "../../lib/auth";
import { Button } from "../ui/button";
import { Card } from "../ui/card";

type DeleteAccountCardProps = {
  accountType: "customer" | "business_owner";
};

export function DeleteAccountCard({
  accountType,
}: DeleteAccountCardProps) {
  const router = useRouter();
  const [isConfirming, setIsConfirming] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const isOwner = accountType === "business_owner";

  async function handleDeleteAccount() {
    setIsDeleting(true);
    setErrorMessage(null);

    try {
      await deleteAccount();
      clearSession();
      router.push("/auth");
    } catch (error: unknown) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "We could not delete your account."
      );
      setIsDeleting(false);
    }
  }

  return (
    <Card className="border border-red-200">
      <h2 className="text-lg font-semibold text-red-800">Delete account</h2>
      <p className="mt-2 text-sm text-brand-600">
        This permanently deletes your {isOwner ? "owner account and all businesses, services, hours, and occupancy records" : "customer account"}.
        This action cannot be undone.
      </p>

      {errorMessage && (
        <p className="mt-3 text-sm text-red-700" role="alert">
          {errorMessage}
        </p>
      )}

      {!isConfirming ? (
        <Button
          type="button"
          variant="outline"
          className="mt-4 border-red-600 text-red-600 hover:bg-red-50"
          onClick={() => setIsConfirming(true)}
        >
          Delete my account
        </Button>
      ) : (
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button
            type="button"
            className="bg-red-700 hover:bg-red-600"
            onClick={handleDeleteAccount}
            disabled={isDeleting}
          >
            {isDeleting ? "Deleting..." : "Yes, permanently delete"}
          </Button>
          <Button
            type="button"
            variant="ghost"
            onClick={() => setIsConfirming(false)}
            disabled={isDeleting}
          >
            Cancel
          </Button>
        </div>
      )}
    </Card>
  );
}
