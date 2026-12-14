"""Small HTTP client for the SocialToAI REST API (https://api.socialtoai.com/v1).

Every tool in this plugin goes through `Client`. It sends the API key in the
Authorization header, waits for a result that runs past the API's 40-second
window (HTTP 202 with a results handle), and turns any error the API returns
into a `SocialToAIError` that carries the API's own code and message.
"""

from __future__ import annotations

import re
import time
import uuid
from typing import Any

import httpx

API_BASE = "https://api.socialtoai.com/v1"
USER_AGENT = "socialtoai-dify-plugin/0.0.1"

# One HTTP request may take up to 40 s on the API side before it answers 202.
REQUEST_TIMEOUT = httpx.Timeout(50.0, connect=10.0)
# The plugin runtime stops a tool call after 120 s; stop polling well before.
POLL_DEADLINE_SECONDS = 95.0


class SocialToAIError(Exception):
    """An error answered by the SocialToAI API, kept as the API wrote it."""

    def __init__(self, code: str, message: str, http_status: int | None = None, body: dict | None = None):
        self.code = code
        self.message = message
        self.http_status = http_status
        self.body = body or {}
        super().__init__(self.render())

    def render(self) -> str:
        err = self.body.get("error") if isinstance(self.body.get("error"), dict) else {}
        parts = [f"SocialToAI error {self.code}: {self.message}"]
        fix = err.get("fix") if isinstance(err.get("fix"), dict) else {}
        if fix.get("param"):
            allowed = fix.get("allowed")
            if allowed:
                parts.append(f"Parameter {fix['param']}; allowed: {', '.join(str(a) for a in allowed)}.")
            else:
                parts.append(f"Parameter: {fix['param']}.")
        if fix.get("note"):
            parts.append(str(fix["note"]))
        if fix.get("action_url"):
            parts.append(f"See {fix['action_url']}")
        if err.get("quote_credits") is not None:
            parts.append(f"Quote: {err['quote_credits']} credits.")
        billing = self.body.get("billing") if isinstance(self.body.get("billing"), dict) else {}
        parts.append(f"Billed: {billing.get('cost_credits') or 0} credits.")
        if self.body.get("request_id"):
            parts.append(f"request_id: {self.body['request_id']}")
        return " ".join(parts)


def _json(response: httpx.Response) -> dict:
    try:
        data = response.json()
    except ValueError:
        raise SocialToAIError(
            "invalid_response",
            f"HTTP {response.status_code} with a body that is not JSON.",
            response.status_code,
        ) from None
    if not isinstance(data, dict):
        raise SocialToAIError("invalid_response", f"HTTP {response.status_code} with an unexpected body.", response.status_code)
    return data


def _raise_for_error(response: httpx.Response, data: dict) -> None:
    err = data.get("error")
    if isinstance(err, dict) and err.get("code"):
        raise SocialToAIError(str(err["code"]), str(err.get("message", "")), response.status_code, data)
    if response.status_code >= 400:
        raise SocialToAIError(f"http_{response.status_code}", response.reason_phrase or "request failed", response.status_code, data)


class Client:
    """One API key, used only in the Authorization header."""

    def __init__(self, key: str):
        key = (key or "").strip()
        if not key:
            raise SocialToAIError("unauthorized", "No API key. Add your SocialToAI API key in the plugin's authorization settings.")
        self._headers = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }

    def get(self, path: str) -> dict:
        return self._send("GET", path, None)

    def post(self, path: str, body: dict) -> dict:
        return self._send("POST", path, body)

    def read_result(self, handle: str) -> dict:
        return self._send("GET", f"/results/{handle.strip()}", None)

    def _send(self, method: str, path: str, body: dict | None) -> dict:
        """Send one call and return the final JSON answer.

        A 202 answer is polled until it ends or the deadline is near; then the
        answer is a dict with status "running" and the handle.
        """
        started = time.monotonic()
        with httpx.Client(timeout=REQUEST_TIMEOUT, follow_redirects=False) as http:
            try:
                if method == "GET":
                    response = http.get(f"{API_BASE}{path}", headers=self._headers)
                else:
                    # A new Idempotency-Key per call: a retry by the transport is never billed twice.
                    headers = {**self._headers, "Idempotency-Key": str(uuid.uuid4())}
                    response = http.post(f"{API_BASE}{path}", headers=headers, json=body or {})
            except httpx.TimeoutException:
                raise SocialToAIError("timeout", "No answer from api.socialtoai.com in time. Failed calls cost nothing.") from None
            except httpx.HTTPError as e:
                raise SocialToAIError("network_error", f"Could not reach api.socialtoai.com: {type(e).__name__}.") from None
            data = _json(response)
            if response.status_code == 202 and data.get("handle"):
                handle = str(data["handle"])
                try:
                    return self._poll(http, handle, float(data.get("retry_after_seconds") or 5), started)
                except httpx.HTTPError:
                    raise SocialToAIError("timeout", f"Lost the connection while reading result {handle}. Read it again later with the same key.") from None
            _raise_for_error(response, data)
            return data

    def _poll(self, http: httpx.Client, handle: str, first_wait: float, started: float) -> dict:
        wait = max(1.0, min(first_wait, 10.0))
        while True:
            if time.monotonic() - started + wait > POLL_DEADLINE_SECONDS:
                return {
                    "status": "running",
                    "handle": handle,
                    "cost_credits": 0,
                    "note": (
                        "Still running; nothing is billed until it ends. The result is kept for 24 hours: "
                        "read it free with the Brand buzz tool's handle input, or at "
                        f"{API_BASE}/results/{handle} with the same key."
                    ),
                }
            time.sleep(wait)
            response = http.get(f"{API_BASE}/results/{handle}", headers=self._headers)
            data = _json(response)
            if response.status_code == 202:
                wait = max(1.0, min(float(data.get("retry_after_seconds") or 5), 10.0))
                continue
            _raise_for_error(response, data)
            return data


# ---------------------------------------------------------------------------
# Shaping the answer
# ---------------------------------------------------------------------------

def cost_of(data: dict) -> int:
    billing = data.get("billing") if isinstance(data.get("billing"), dict) else {}
    if isinstance(billing.get("cost_credits"), int):
        return billing["cost_credits"]
    if isinstance(data.get("cost_credits"), int):
        return data["cost_credits"]
    return 0


def shape_envelope(data: dict) -> dict:
    """Turn a flat Envelope into the plugin's common output.

    A per-cell failure (status error/timeout/not_supported under HTTP 200) is
    raised with the API's code and message, so the user sees why nothing came.
    """
    if data.get("status") == "running":
        return {"status": "running", "items": [], "count": 0, "cost_credits": 0, **data}

    err = data.get("error")
    if data.get("status") in ("error", "timeout", "not_supported") and isinstance(err, dict):
        raise SocialToAIError(str(err.get("code", data["status"])), str(err.get("message", "")), 200, data)

    items = data.get("items") or []
    billing = data.get("billing") if isinstance(data.get("billing"), dict) else {}
    page = data.get("page") if isinstance(data.get("page"), dict) else {}
    out: dict[str, Any] = {
        "platform": data.get("platform"),
        "action": data.get("action"),
        "status": data.get("status"),
        "count": len(items),
        "items": items,
        "cost_credits": cost_of(data),
        "balance_credits": billing.get("balance_credits"),
        "billing": billing.get("display"),
        "has_more": bool(page.get("has_more")),
        "next_cursor": page.get("cursor"),
        "request_id": data.get("request_id"),
    }
    for key in ("empty_reason", "warnings", "unavailable", "includes"):
        if data.get(key):
            out[key] = data[key]
    return out


# ---------------------------------------------------------------------------
# Building request bodies
# ---------------------------------------------------------------------------

def clean(params: dict) -> dict:
    """Drop empty values so the API applies its own defaults."""
    out = {}
    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        out[key] = value.strip() if isinstance(value, str) else value
    return out


def common_paging(tool_parameters: dict) -> dict:
    return clean(
        {
            "limit": tool_parameters.get("limit"),
            "cursor": tool_parameters.get("cursor"),
            "max_cost_credits": tool_parameters.get("max_cost_credits"),
        }
    )


_X_STATUS = re.compile(r"/status(?:es)?/(\d+)")
_BILI_BV = re.compile(r"(BV[0-9A-Za-z]{10})")

# Platforms whose comments call takes only an id, never a link.
_COMMENTS_ID_ONLY = {"bilibili", "x", "facebook", "wechat_channels", "zhihu"}


def is_link(value: str) -> bool:
    return value.lower().startswith(("http://", "https://"))


def content_target(platform: str, value: str, action: str) -> dict:
    """A post given as a link or an id, as the API wants it."""
    value = (value or "").strip()
    if not value:
        return {}
    if not is_link(value):
        return {"id": value}
    # Pull the id out of a link where this call takes only an id.
    if platform == "x" and action == "comments":
        m = _X_STATUS.search(value)
        if m:
            return {"id": m.group(1)}
    if platform == "bilibili":
        m = _BILI_BV.search(value)
        if m:
            return {"id": m.group(1)}
    if action == "comments" and platform in _COMMENTS_ID_ONLY:
        return {"id": value}  # the API answers with what it needs
    return {"url": value}


# How each platform names an account in user_posts / user_profile (live catalog, 2026-12-10).
_ACCOUNT_KEYS: dict[str, dict[str, set[str]]] = {
    "user_posts": {
        "bilibili": {"id"}, "douyin": {"id", "url"}, "facebook": {"id", "username", "url"},
        "instagram": {"username"}, "kuaishou": {"id"}, "linkedin": {"username", "url"},
        "reddit": {"username"}, "telegram": {"username"}, "threads": {"username"},
        "tiktok": {"username"}, "wechat": {"id"}, "wechat_channels": {"id"}, "weibo": {"id"},
        "x": {"username"}, "xiaohongshu": {"id", "url"}, "youtube": {"id", "username"},
        "zhihu": {"username"},
    },
    "user_profile": {
        "bilibili": {"id"}, "douyin": {"id", "url"}, "facebook": {"id", "username", "url"},
        "instagram": {"username"}, "kuaishou": {"id"}, "linkedin": {"username", "url"},
        "reddit": {"username"}, "telegram": {"username"}, "threads": {"username"},
        "tiktok": {"id", "username"}, "wechat": {"id"}, "wechat_channels": {"id"}, "weibo": {"id"},
        "x": {"id", "username"}, "xiaohongshu": {"id", "url"}, "youtube": {"id", "username"},
        "zhihu": {"username"},
    },
}


def account_target(platform: str, value: str, kind: str | None, action: str) -> dict:
    """An account given as a link, a username or an id, as the API wants it."""
    value = (value or "").strip()
    if not value:
        return {}
    kind = (kind or "auto").strip().lower()
    if kind in ("username", "id", "url"):
        return {kind: value.lstrip("@") if kind == "username" else value}
    accepted = _ACCOUNT_KEYS.get(action, {}).get(platform, {"id", "username", "url"})
    if is_link(value):
        return {"url": value}
    if accepted == {"id"} or accepted == {"id", "url"}:
        return {"id": value}
    if "id" not in accepted:
        return {"username": value.lstrip("@")}
    # Both are taken: decide by its shape.
    if value.startswith("@"):
        return {"username": value[1:]}
    if platform == "youtube":
        return {"id": value} if re.fullmatch(r"UC[0-9A-Za-z_-]{22}", value) else {"username": value}
    return {"id": value} if value.isdigit() else {"username": value}


# ---------------------------------------------------------------------------
# Tool output
# ---------------------------------------------------------------------------

def client_for(tool) -> Client:
    key = str((tool.runtime.credentials or {}).get("api_key") or "")
    client = Client(key)
    return client


def emit(tool, result: dict):
    """One JSON message with everything, plus workflow variables (see output_schema)."""
    yield tool.create_json_message(result)
    yield tool.create_variable_message("items", result.get("items") or [])
    yield tool.create_variable_message("count", int(result.get("count") or 0))
    yield tool.create_variable_message("cost_credits", int(result.get("cost_credits") or 0))
    yield tool.create_variable_message("has_more", bool(result.get("has_more")))
    yield tool.create_variable_message("next_cursor", str(result.get("next_cursor") or ""))
