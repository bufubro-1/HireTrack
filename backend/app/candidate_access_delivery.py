"""Transient SES code delivery with bounded calls and no automatic retry.

The runtime supplies a reviewed SES client; importing this module requires no
AWS SDK or credentials. Codes exist only in the current call's email payload.
"""

from typing import Any, Literal, Protocol

from pydantic import EmailStr, TypeAdapter

from app.ses_client import require_bounded_ses_client

DeliveryOutcome = Literal["accepted", "rejected", "unknown"]


class CandidateCodeSender(Protocol):
    def send_code(
        self, *, recipient: str, code: str, expires_in: int
    ) -> DeliveryOutcome: ...


class SesCandidateCodeSender:
    def __init__(self, client: Any, sender_email: str):
        require_bounded_ses_client(client)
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
