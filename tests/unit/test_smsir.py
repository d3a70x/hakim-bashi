import io
import json
from unittest.mock import patch

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.exceptions import SmsDeliveryError
from app.modules.notifications.sms import SmsIrProvider


class Response(io.BytesIO):
    status = 200


def test_smsir_verify_payload_and_rejection() -> None:
    provider = SmsIrProvider(
        Settings(sms_mode="smsir", sms_api_token=SecretStr("test-key"), sms_template_id=582150)
    )
    with patch("urllib.request.urlopen", return_value=Response(b'{"status":1}')) as send:
        provider._send("+989123456789", "012345")
    request = send.call_args.args[0]
    assert request.full_url == "https://api.sms.ir/v1/send/verify"
    assert request.get_header("X-api-key") == "test-key"
    assert json.loads(request.data) == {
        "mobile": "09123456789",
        "templateId": 582150,
        "parameters": [{"name": "CODE", "value": "012345"}],
    }
    with patch("urllib.request.urlopen", return_value=Response(b'{"status":0}')):
        with pytest.raises(SmsDeliveryError):
            provider._send("+989123456789", "012345")
