from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

SUPPORTED_SERVICES = {"authentication", "payments", "mobile_app", "notifications"}

_SERVICE_STATUS = {
    "authentication": {
        "status": "operational",
        "incident": None,
    },
    "payments": {
        "status": "degraded",
        "incident": "Повышенная задержка подтверждения части платежей.",
    },
    "mobile_app": {
        "status": "operational",
        "incident": None,
    },
    "notifications": {
        "status": "operational",
        "incident": None,
    },
}


def check_service_status(service_name: str) -> dict[str, Any]:
    normalized = service_name.strip().lower()
    logger.info("Tool called: check_service_status service=%s", normalized)
    if normalized not in SUPPORTED_SERVICES:
        raise ValueError(f"Unsupported service: {service_name}")
    payload = dict(_SERVICE_STATUS[normalized])
    payload["service_name"] = normalized
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    return payload
