from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import clean, client_for, content_target, emit, shape_envelope


class ContentDetailTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        platform = str(tool_parameters.get("platform") or "")
        body = clean(
            {
                "platform": platform,
                "max_cost_credits": tool_parameters.get("max_cost_credits"),
            }
        )
        body.update(content_target(platform, str(tool_parameters.get("target") or ""), "detail"))
        if tool_parameters.get("include_transcript"):
            body["include"] = ["transcript"]
        data = client_for(self).post("/detail", body)
        yield from emit(self, shape_envelope(data))
