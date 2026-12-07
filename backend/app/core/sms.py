from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass(frozen=True)
class SmsResult:
    status: str
    provider_confirmed: bool = False
    provider_message_id: str | None = None
    error: str | None = None


async def send_sms(to_number: str, message: str) -> SmsResult:
    """Send an SMS, or return an explicit demo/unavailable status.

    A successful status is returned only after Twilio responds with HTTP 201
    and a provider message SID.
    """
    if settings.SMS_PROVIDER in {"demo", ""}:
        return SmsResult(
            status="demo",
            error="Demo notification mode: no SMS provider was configured.",
        )

    if settings.SMS_PROVIDER != "twilio":
        return SmsResult(
            status="unavailable",
            error=f"Unsupported SMS provider: {settings.SMS_PROVIDER}",
        )

    if not all(
        (
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_AUTH_TOKEN,
            settings.TWILIO_FROM_NUMBER,
        )
    ):
        return SmsResult(
            status="unavailable",
            error="Twilio credentials are incomplete.",
        )

    endpoint = (
        "https://api.twilio.com/2010-04-01/Accounts/"
        f"{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                endpoint,
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                data={
                    "To": to_number,
                    "From": settings.TWILIO_FROM_NUMBER,
                    "Body": message,
                },
            )
        if response.status_code != 201:
            return SmsResult(
                status="failed",
                error=f"SMS provider returned HTTP {response.status_code}.",
            )
        provider_message_id = response.json().get("sid")
        if not provider_message_id:
            return SmsResult(
                status="failed",
                error="SMS provider did not return a message identifier.",
            )
        return SmsResult(
            status="sent",
            provider_confirmed=True,
            provider_message_id=provider_message_id,
        )
    except httpx.HTTPError as error:
        return SmsResult(status="failed", error=str(error))
