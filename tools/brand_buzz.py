from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import SocialToAIError, clean, client_for, cost_of, emit


def _split(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [part.strip() for part in str(value or "").replace("，", ",").split(",") if part.strip()]


def _shape(data: dict) -> dict:
    """Keep the whole answer and add the plugin's common fields on top."""
    out = dict(data)
    out["cost_credits"] = 0 if data.get("status") in ("quote", "running") else cost_of(data)
    items = data.get("items")
    out["items"] = items if isinstance(items, list) else []
    out["count"] = len(out["items"])
    return out


class BrandBuzzTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        client = client_for(self)

        handle = str(tool_parameters.get("handle") or "").strip()
        if handle:
            yield from emit(self, _shape(client.read_result(handle)))
            return

        brand = str(tool_parameters.get("brand") or "").strip()
        if not brand:
            raise SocialToAIError("invalid_params", "brand is required (or give handle to read a result). Nothing was billed.")

        body = clean(
            {
                "brand": brand,
                "about": tool_parameters.get("about"),
                "window": tool_parameters.get("window"),
                "scale": tool_parameters.get("scale"),
                "max_cost_credits": tool_parameters.get("max_cost_credits"),
            }
        )
        platforms = _split(tool_parameters.get("platforms"))
        if platforms:
            body["platforms"] = platforms
        compare_with = _split(tool_parameters.get("compare_with"))
        if compare_with:
            body["compare_with"] = compare_with

        mode = str(tool_parameters.get("mode") or "quote").strip().lower()
        if mode == "quote":
            body["confirm"] = False
        elif mode == "run":
            body["confirm"] = True

        data = client.post("/tools/brand_buzz", body)
        yield from emit(self, _shape(data))
