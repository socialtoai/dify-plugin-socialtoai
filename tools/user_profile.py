from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import account_target, client_for, clean, emit, shape_envelope


class UserProfileTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        platform = str(tool_parameters.get("platform") or "")
        body = clean({"platform": platform, "max_cost_credits": tool_parameters.get("max_cost_credits")})
        body.update(
            account_target(
                platform,
                str(tool_parameters.get("account") or ""),
                tool_parameters.get("account_type"),
                "user_profile",
            )
        )
        data = client_for(self).post("/user_profile", body)
        yield from emit(self, shape_envelope(data))
