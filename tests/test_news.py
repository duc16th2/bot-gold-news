import copy
import json
import os
import unittest
from unittest.mock import patch

import requests
import news


ITEMS = [{"title": "Gold rises", "source": "Test", "desc": "", "link": "https://example.com"}]
RESULT = {"summary": "Tin hỗ trợ giá vàng", "items": [{"i": 0, "impact": "bearish", "why": "Áp lực"}], "news_bias": -1}


class AiTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_selection(self):
        self.assertEqual(news._ai_provider(), "none")
        os.environ["XAI_API_KEY"] = "test-grok"
        self.assertEqual(news._ai_provider(), "grok")
        os.environ["OPENAI_API_KEY"] = "test-openai"
        self.assertEqual(news._ai_provider(), "openai")
        os.environ["ANTHROPIC_API_KEY"] = "test-claude"
        self.assertEqual(news._ai_provider(), "claude")
        # Cấu hình chọn tay cũ không được ghi đè thứ tự theo key.
        os.environ["AI_PROVIDER"] = "grok"
        self.assertEqual(news._ai_provider(), "claude")

    def test_all_key_combinations(self):
        from itertools import product
        keys = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY")
        providers = ("claude", "openai", "grok")
        for present in product((False, True), repeat=3):
            with self.subTest(present=present), patch.dict(os.environ, {}, clear=True):
                for key, enabled in zip(keys, present):
                    os.environ[key] = "test" if enabled else "  "
                expected = next((p for p, enabled in zip(providers, present) if enabled), "none")
                self.assertEqual(news._ai_provider(), expected)

    def gather(self):
        with patch("news.fetch_news", return_value=copy.deepcopy(ITEMS)), patch("news.fetch_calendar", return_value=[]):
            return news.gather("test context")

    @patch("news.requests.post")
    def test_openai(self, post):
        os.environ.update(AI_PROVIDER="chatgpt", OPENAI_API_KEY="test", OPENAI_MODEL="custom-model")
        post.return_value.json.return_value = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(RESULT)}}]}
        result = self.gather()
        self.assertEqual(result["method"], "openai")
        self.assertEqual(result["bias"], -1)
        self.assertEqual(result["items"][0]["impact"], "bearish")
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.openai.com/v1/chat/completions")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test")
        self.assertEqual(kwargs["json"]["model"], "custom-model")
        self.assertEqual(kwargs["json"]["response_format"], {"type": "json_object"})

    @patch("news.requests.post")
    def test_openai_default_model(self, post):
        os.environ.update(AI_PROVIDER="openai", OPENAI_API_KEY="test")
        post.return_value.json.return_value = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(RESULT)}}]}
        for configured in [None, ""]:
            if configured is not None:
                os.environ["OPENAI_MODEL"] = configured
            self.assertEqual(self.gather()["method"], "openai")
            payload = post.call_args.kwargs["json"]
            self.assertEqual(payload["model"], "gpt-6.2-astra")
            self.assertEqual(payload["max_completion_tokens"], 16384)

    @patch("news.requests.post")
    def test_grok(self, post):
        os.environ.update(AI_PROVIDER="xai", XAI_API_KEY="test-xai")
        post.return_value.json.return_value = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(RESULT)}}]}
        for model, expected in [("", "grok-4.7"), ("custom-grok", "custom-grok")]:
            with self.subTest(model=model):
                os.environ["XAI_MODEL"] = model
                result = self.gather()
                self.assertEqual(result["method"], "grok")
                self.assertEqual(result["bias"], -1)
                self.assertEqual(result["items"][0]["impact"], "bearish")
                args, kwargs = post.call_args
                self.assertEqual(args[0], "https://api.x.ai/v1/chat/completions")
                self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-xai")
                self.assertEqual(kwargs["json"]["model"], expected)
                self.assertEqual(kwargs["json"]["response_format"], {"type": "json_object"})

    @patch("news.requests.post")
    def test_claude_compatibility(self, post):
        os.environ["ANTHROPIC_API_KEY"] = "test"
        post.return_value.json.return_value = {"content": [{"type": "text", "text": json.dumps(RESULT)}]}
        self.assertEqual(self.gather()["method"], "claude")
        self.assertEqual(post.call_args.args[0], "https://api.anthropic.com/v1/messages")

    @patch("news.requests.post")
    def test_no_call_without_key_or_items(self, post):
        self.assertEqual(self.gather()["method"], "keyword")
        os.environ["AI_PROVIDER"] = "openai"
        self.assertEqual(self.gather()["method"], "keyword")
        os.environ["OPENAI_API_KEY"] = "test"
        self.assertIsNone(news._llm_analyze([], [], ""))
        os.environ["OPENAI_API_KEY"] = "  "
        self.assertEqual(self.gather()["method"], "keyword")
        post.assert_not_called()

    @patch("news.requests.post")
    def test_api_failure(self, post):
        for provider in ("openai", "grok"):
            os.environ.update(OPENAI_API_KEY="test" if provider == "openai" else "",
                              XAI_API_KEY="test" if provider == "grok" else "")
            for error in [requests.Timeout(), requests.HTTPError("401"), requests.HTTPError("429")]:
                post.side_effect = error
                self.assertEqual(self.gather()["method"], "keyword")

    @patch("news.requests.post")
    def test_invalid_response_preserves_keyword_labels(self, post):
        for provider in ("openai", "grok"):
            os.environ.update(OPENAI_API_KEY="test" if provider == "openai" else "",
                              XAI_API_KEY="test" if provider == "grok" else "")
            malformed = dict(RESULT, items=RESULT["items"] + [{"i": "bad"}])
            for content, reason in [("not json", "stop"), (json.dumps(RESULT), "length"), (json.dumps(malformed), "stop")]:
                post.return_value.json.return_value = {"choices": [{"finish_reason": reason, "message": {"content": content}}]}
                result = self.gather()
                self.assertEqual(result["method"], "keyword")
                self.assertEqual(result["items"][0]["impact"], "bullish")
                self.assertIsNone(result["summary"])


if __name__ == "__main__":
    unittest.main()
