from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import account_target, client_for, clean, common_paging, emit, shape_envelope


class UserPostsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        platform = str(tool_parameters.get("platform") or "")
        body = clean({"platform": platform, "sort": tool_parameters.get("sort")})
        body.update(
            account_target(
                platform,
                str(tool_parameters.get("account") or ""),
                tool_parameters.get("account_type"),
                "user_posts",
            )
        )
        body.update(common_paging(tool_parameters))
        data = client_for(self).post("/user_posts", body)
        yield from emit(self, shape_envelope(data))
