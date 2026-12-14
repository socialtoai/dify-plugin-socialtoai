from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import clean, client_for, common_paging, content_target, emit, shape_envelope


class CommentsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        platform = str(tool_parameters.get("platform") or "")
        body = clean({"platform": platform, "sort": tool_parameters.get("sort")})
        body.update(content_target(platform, str(tool_parameters.get("target") or ""), "comments"))
        body.update(common_paging(tool_parameters))
        data = client_for(self).post("/comments", body)
        yield from emit(self, shape_envelope(data))
