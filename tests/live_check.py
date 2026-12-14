"""Live check against the production API: one real call per tool.

Needs SOCIALTOAI_API_KEY in the environment (never printed). Every call is
capped with max_cost_credits=2; Brand buzz is asked for its quote only (free).
Run from the plugin root:  python tests/live_check.py
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from provider.socialtoai import SocialToAIProvider  # noqa: E402
from socialtoai_client import Client  # noqa: E402
from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402
from tools.brand_buzz import BrandBuzzTool  # noqa: E402
from tools.comments import CommentsTool  # noqa: E402
from tools.content_detail import ContentDetailTool  # noqa: E402
from tools.search import SearchTool  # noqa: E402
from tools.user_posts import UserPostsTool  # noqa: E402
from tools.user_profile import UserProfileTool  # noqa: E402

KEY = os.environ.get("SOCIALTOAI_API_KEY", "")
if not KEY:
    sys.exit("SOCIALTOAI_API_KEY is not set")
CREDS = {"api_key": KEY}


def run(tool_cls, params):
    tool = tool_cls.from_credentials(CREDS)
    out = {}
    for msg in tool.invoke(params):
        if msg.type.value == "json":
            out = msg.message.json_object
    return out


def balance():
    return Client(KEY).get("/account").get("balance_credits")


def main():
    total = 0
    before = balance()
    print(f"balance before: {before}")

    SocialToAIProvider().validate_credentials(CREDS)
    print("credential check, right key: passed")
    try:
        SocialToAIProvider().validate_credentials({"api_key": "sk_wrong_key_for_test"})
        print("credential check, wrong key: NOT refused")
    except ToolProviderCredentialValidationError as e:
        print(f"credential check, wrong key: refused -> {str(e)[:160]}")

    r = run(SearchTool, {"platform": "reddit", "query": "standing desk", "limit": 3, "max_cost_credits": 2})
    total += r["cost_credits"]
    print(f"search reddit: status={r['status']} count={r['count']} cost={r['cost_credits']}")
    first = r["items"][0] if r["items"] else {}

    r = run(CommentsTool, {"platform": "reddit", "target": first.get("url") or first.get("id"), "limit": 3, "max_cost_credits": 2})
    total += r["cost_credits"]
    print(f"comments reddit: status={r['status']} count={r['count']} cost={r['cost_credits']}")

    r = run(UserPostsTool, {"platform": "reddit", "account": "nasa", "account_type": "auto", "limit": 3, "max_cost_credits": 2})
    total += r["cost_credits"]
    print(f"user_posts reddit: status={r['status']} count={r['count']} cost={r['cost_credits']}")

    r = run(UserProfileTool, {"platform": "x", "account": "NASA", "account_type": "auto", "max_cost_credits": 2})
    total += r["cost_credits"]
    print(f"user_profile x: status={r['status']} count={r['count']} cost={r['cost_credits']}")

    r = run(ContentDetailTool, {"platform": "x", "target": "2108198226532708497", "max_cost_credits": 2})
    total += r["cost_credits"]
    print(f"content_detail x: status={r['status']} count={r['count']} cost={r['cost_credits']}")

    r = run(BrandBuzzTool, {"brand": "Notion", "platforms": "reddit", "window": "30d", "scale": "small", "mode": "quote"})
    total += r["cost_credits"]
    quote = (r.get("quote") or {}).get("credits")
    print(f"brand_buzz quote: status={r.get('status')} quote={quote} cost={r['cost_credits']}")

    try:
        run(SearchTool, {"platform": "reddit", "query": "", "max_cost_credits": 2})
    except Exception as e:
        print(f"error path (empty query): {str(e)[:160]}")

    after = balance()
    print(f"balance after: {after}; spent by balance: {before - after}; sum of cost_credits: {total}")


if __name__ == "__main__":
    main()
