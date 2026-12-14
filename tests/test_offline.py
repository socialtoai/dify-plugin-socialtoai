"""Offline tests: no network, no key. Run from the plugin root:

    python -m unittest discover -s tests -p "test_*.py"
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

import httpx
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import socialtoai_client as sc  # noqa: E402
from dify_plugin import Tool, ToolProvider  # noqa: E402
from dify_plugin.core.utils.class_loader import load_single_subclass_from_source  # noqa: E402
from dify_plugin.entities.tool import ToolConfiguration, ToolProviderConfiguration  # noqa: E402

TOOLS = ["search", "content_detail", "comments", "user_posts", "user_profile", "brand_buzz"]


def fake_http(handler):
    """Make socialtoai_client talk to `handler` instead of the network."""
    real = httpx.Client

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real(*args, **kwargs)

    return mock.patch.object(sc.httpx, "Client", side_effect=factory)


class ManifestTest(unittest.TestCase):
    def test_provider_and_tools_load(self):
        provider = yaml.safe_load((ROOT / "provider/socialtoai.yaml").read_text())
        ToolProviderConfiguration.model_validate(provider)
        self.assertEqual(provider["tools"], [f"tools/{t}.yaml" for t in TOOLS])
        cls = load_single_subclass_from_source(
            module_name="provider.socialtoai", script_path=str(ROOT / "provider/socialtoai.py"), parent_type=ToolProvider
        )
        self.assertTrue(issubclass(cls, ToolProvider))
        for name in TOOLS:
            conf = ToolConfiguration.model_validate(yaml.safe_load((ROOT / f"tools/{name}.yaml").read_text()))
            self.assertEqual(conf.identity.name, name)
            cls = load_single_subclass_from_source(
                module_name=f"tools.{name}", script_path=str(ROOT / conf.extra.python.source), parent_type=Tool
            )
            self.assertTrue(issubclass(cls, Tool))

    def test_manifest_fields(self):
        m = yaml.safe_load((ROOT / "manifest.yaml").read_text())
        self.assertEqual((m["author"], m["name"], m["version"]), ("socialtoai", "socialtoai", "0.0.1"))
        self.assertEqual(m["tags"], ["social", "search"])
        self.assertEqual(m["network"]["domains"], ["api.socialtoai.com"])
        self.assertIn("zh_Hans", m["description"])


class TargetTest(unittest.TestCase):
    def test_content_target(self):
        self.assertEqual(sc.content_target("reddit", "t3_abc", "comments"), {"id": "t3_abc"})
        self.assertEqual(sc.content_target("x", "https://x.com/a/status/123", "comments"), {"id": "123"})
        self.assertEqual(sc.content_target("x", "https://x.com/a/status/123", "detail"), {"url": "https://x.com/a/status/123"})
        self.assertEqual(sc.content_target("bilibili", "https://www.bilibili.com/video/BV1ECeJ65EZS/", "detail"), {"id": "BV1ECeJ65EZS"})

    def test_account_target(self):
        self.assertEqual(sc.account_target("reddit", "@nasa", "auto", "user_posts"), {"username": "nasa"})
        self.assertEqual(sc.account_target("weibo", "1234", "auto", "user_posts"), {"id": "1234"})
        self.assertEqual(sc.account_target("x", "11348282", "auto", "user_profile"), {"id": "11348282"})
        self.assertEqual(sc.account_target("x", "NASA", "auto", "user_profile"), {"username": "NASA"})
        self.assertEqual(sc.account_target("youtube", "UCLA_DiR1FfKNvjuUpBHmylQ", "auto", "user_posts"), {"id": "UCLA_DiR1FfKNvjuUpBHmylQ"})
        self.assertEqual(sc.account_target("tiktok", "nasa", "id", "user_profile"), {"id": "nasa"})
        self.assertEqual(sc.account_target("douyin", "https://www.douyin.com/user/x", "auto", "user_posts"), {"url": "https://www.douyin.com/user/x"})


class ClientTest(unittest.TestCase):
    def test_error_keeps_api_code_and_message(self):
        body = {"request_id": "req_1", "schema_version": "v1",
                "error": {"code": "unauthorized", "message": "The API key is missing.", "retryable": False, "fix": {}}}
        with fake_http(lambda req: httpx.Response(401, json=body)):
            with self.assertRaises(sc.SocialToAIError) as ctx:
                sc.Client("bad").get("/account")
        self.assertEqual(ctx.exception.code, "unauthorized")
        self.assertIn("The API key is missing.", str(ctx.exception))
        self.assertNotIn("bad", str(ctx.exception).replace("Billed", ""))

    def test_key_goes_in_bearer_header(self):
        seen = {}

        def handler(req):
            seen["auth"] = req.headers.get("authorization")
            seen["idem"] = req.headers.get("idempotency-key")
            return httpx.Response(200, json={"status": "ok", "items": [{"id": "1"}], "billing": {"cost_credits": 2}})

        with fake_http(handler):
            out = sc.shape_envelope(sc.Client(" k1 ").post("/search", {"platform": "reddit", "query": "q"}))
        self.assertEqual(seen["auth"], "Bearer k1")
        self.assertTrue(seen["idem"])
        self.assertEqual((out["count"], out["cost_credits"]), (1, 2))

    def test_202_is_polled(self):
        calls = []

        def handler(req):
            calls.append(req.url.path)
            if req.method == "POST":
                return httpx.Response(202, json={"status": "running", "handle": "res_1", "retry_after_seconds": 1})
            return httpx.Response(200, json={"status": "ok", "items": [], "billing": {"cost_credits": 0}})

        with fake_http(handler), mock.patch.object(sc.time, "sleep"):
            data = sc.Client("k").post("/search", {})
        self.assertEqual(data["status"], "ok")
        self.assertEqual(calls, ["/v1/search", "/v1/results/res_1"])

    def test_cell_error_is_raised(self):
        data = {"status": "error", "items": [], "billing": {"cost_credits": 0},
                "error": {"code": "temporarily_unavailable", "message": "This call is paused for now.", "retryable": True, "fix": {}}}
        with self.assertRaises(sc.SocialToAIError) as ctx:
            sc.shape_envelope(data)
        self.assertEqual(ctx.exception.code, "temporarily_unavailable")


if __name__ == "__main__":
    unittest.main()
