"""Transient SES code delivery with bounded calls and no automatic retry.

The runtime supplies a reviewed SES client; importing this module requires no
AWS SDK or credentials. Codes exist only in the current call's email payload.
"""

from typing import Any, Literal, Protocol

from pydantic import EmailStr, TypeAdapter

DeliveryOutcome = Literal["accepted", "rejected", "unknown"]


class CandidateCodeSender(Protocol):
    def send_code(
        self, *, recipient: str, code: str, expires_in: int
    ) -> DeliveryOutcome: ...


class SesCandidateCodeSender:
    def __init__(self, client: Any, sender_email: str):
        config = getattr(getattr(client, "meta", None), "config", None)
        retries = getattr(config, "retries", None) or {}
        attempts = retries.get("total_max_attempts")
        no_retries = (
            attempts == 1 if attempts is not None else retries.get("max_attempts") == 0
        )
        timeouts = (
            getattr(config, "connect_timeout", None),
            getattr(config, "read_timeout", None),
        )
        if not no_retries or any(
            not isinstance(value, (int, float)) or not 0 < value <= 5
            for value in timeouts
        ):
            raise ValueError(
                "SES candidate sender requires bounded timeouts and no retries"
            )
        self.client = client
        self.sender_email = str(TypeAdapter(EmailStr).validate_python(sender_email))

    def send_code(
        self, *, recipient: str, code: str, expires_in: int
    ) -> DeliveryOutcome:
        try:
            result = self.client.send_email(
                Source=self.sender_email,
                Destination={"ToAddresses": [recipient]},
                Message={
                    "Subject": {
                        "Data": "Your HireTrack access code",
                        "Charset": "UTF-8",
                    },
                    "Body": {
                        "Text": {
                            "Data": f"Your HireTrack access code is {code}. It expires in {expires_in // 60} minutes. If you did not request this code, ignore this email.",
                            "Charset": "UTF-8",
                        }
                    },
                },
            )
            return (
                "accepted"
                if isinstance(result, dict)
                and isinstance(result.get("MessageId"), str)
                and result["MessageId"]
                else "unknown"
            )
        except Exception as exc:
            response = getattr(exc, "response", None)
            error = response.get("Error", {}) if isinstance(response, dict) else {}
            if isinstance(error, dict) and error.get("Code") in {
                "MessageRejected",
                "MailFromDomainNotVerifiedException",
                "ConfigurationSetDoesNotExistException",
                "ConfigurationSetSendingPausedException",
                "AccountSendingPausedException",
                "Throttling",
                "ThrottlingException",
            }:
                return "rejected"
            return "unknown"
