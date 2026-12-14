from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from socialtoai_client import clean, client_for, common_paging, emit, shape_envelope


class SearchTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        body = clean(
            {
                "platform": tool_parameters.get("platform"),
                "query": tool_parameters.get("query"),
                "sort": tool_parameters.get("sort"),
                "published_within": tool_parameters.get("published_within"),
            }
        )
        body.update(common_paging(tool_parameters))
        data = client_for(self).post("/search", body)
        yield from emit(self, shape_envelope(data))
