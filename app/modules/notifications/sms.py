"""Development and webhook SMS providers with bounded retries and safe errors."""

import asyncio
import json
import urllib.error
import urllib.request
from typing import Protocol

from app.core.config import Settings
from app.core.exceptions import SmsDeliveryError


class SmsProvider(Protocol):
    async def send_code(self, mobile: str, code: str) -> None: ...
    async def send(self, mobile: str, message: str) -> None: ...


class MockSmsProvider:
    """No-op provider for development and tests; it never persists codes or logs messages."""

    async def send_code(self, mobile: str, code: str) -> None:
        del mobile, code

    async def send(self, mobile: str, message: str) -> None:
        del mobile, message


class WebhookSmsProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_code(self, mobile: str, code: str) -> None:
        await self.send(mobile, f"Hakim Bashi verification code: {code}")

    async def send(self, mobile: str, message: str) -> None:
        await asyncio.to_thread(self._send_with_retries, mobile, message)

    def _send_with_retries(self, mobile: str, message: str) -> None:
        assert self.settings.sms_webhook_url is not None
        assert self.settings.sms_api_token is not None
        body = json.dumps({"to": mobile, "message": message}).encode()
        request = urllib.request.Request(
            self.settings.sms_webhook_url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.settings.sms_api_token.get_secret_value()}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=5) as response:
                    if not 200 <= response.status < 300:
                        raise OSError("SMS provider rejected the request")
                return
            except (urllib.error.URLError, TimeoutError, OSError):
                if attempt == 2:
                    raise RuntimeError("SMS delivery failed") from None
                import time

                time.sleep(0.2 * 2**attempt)


class SmsIrProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send_code(self, mobile: str, code: str) -> None:
        await asyncio.to_thread(self._send, mobile, code)

    async def send(self, mobile: str, message: str) -> None:
        raise SmsDeliveryError("A separate SMS template is required for notifications.")

    def _send(self, mobile: str, code: str) -> None:
        assert self.settings.sms_api_token is not None
        request = urllib.request.Request(
            "https://api.sms.ir/v1/send/verify",
            data=json.dumps(
                {
                    "mobile": "0" + mobile.removeprefix("+98"),
                    "templateId": self.settings.sms_template_id,
                    "parameters": [{"name": "CODE", "value": code}],
                }
            ).encode(),
            headers={
                "x-api-key": self.settings.sms_api_token.get_secret_value(),
                "Content-Type": "application/json",
                "Accept": "text/plain",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                result = json.load(response)
                if not 200 <= response.status < 300 or result.get("status") != 1:
                    raise ValueError
        except (urllib.error.URLError, OSError, ValueError):
            raise SmsDeliveryError("ارسال پیامک ممکن نشد. دوباره تلاش کنید.") from None


def create_sms_provider(settings: Settings) -> SmsProvider:
    if settings.sms_mode == "smsir":
        return SmsIrProvider(settings)
    return MockSmsProvider() if settings.sms_mode == "mock" else WebhookSmsProvider(settings)
