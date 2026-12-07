# After-hours security alerts

Krowdly uses transparent rules for this feature:

- Weekly business hours come from the existing seven-day hours configuration.
- A date exception can close the business for a holiday.
- Trusted weekday windows cover recurring staff or cleaning access.
- A configurable grace period prevents alerts immediately around opening and closing.
- The camera worker sends consecutive presence-frame counts. The backend requires the configured number of confirming frames before creating an alert.
- A per-camera event state keeps one continuous presence event from creating duplicate alerts. The configured number of empty frames clears the event.

The owner dashboard shows every stored alert and its notification status. Status `sent` means the SMS provider confirmed the request. Status `demo` means no SMS was sent. `unavailable`, `failed`, and `disabled` are explicit non-success states.

## SMS configuration

The default is demo mode:

```env
SMS_PROVIDER=demo
```

For Twilio delivery, set all values in `backend/.env`:

```env
SMS_PROVIDER=twilio
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_FROM_NUMBER=...
```

The owner must verify a phone number from the owner dashboard before an alert can be sent. Alert SMS contains only the business name, detection time, and reason; it never includes camera footage or screenshots.
