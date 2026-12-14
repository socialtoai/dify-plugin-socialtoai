from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from socialtoai_client import Client, SocialToAIError


class SocialToAIProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        # GET /v1/account is free: it only says whose key this is and its balance.
        try:
            Client(str(credentials.get("api_key") or "")).get("/account")
        except SocialToAIError as e:
            raise ToolProviderCredentialValidationError(str(e)) from None
        except Exception as e:
            raise ToolProviderCredentialValidationError(f"Could not check the key: {type(e).__name__}.") from None
