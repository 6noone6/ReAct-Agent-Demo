import json

from tools import web_scraper, wikipedia_tool


class DummyResponse:
    def __init__(self, text: str, status_code: int = 200, url: str = "https://example.com"):
        self.text = text
        self.status_code = status_code
        self.url = url
        self.encoding = None
        self.apparent_encoding = "utf-8"

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "query": {
                "search": [
                    {"title": "Python", "snippet": "<span class=\"searchmatch\">Language</span>"}
                ]
            }
        }


def test_read_webpage_success(monkeypatch):
    def fake_get(*args, **kwargs):
        return DummyResponse("<html><body><h1>Hello</h1><script>a=1</script></body></html>")

    monkeypatch.setattr(web_scraper.requests, "get", fake_get)
    payload = json.loads(web_scraper.read_webpage("https://example.com"))

    assert payload["ok"] is True
    assert payload["error"] is None
    assert "Hello" in payload["content"]
    assert payload["meta"]["source_url"] == "https://example.com"


def test_read_webpage_failure(monkeypatch):
    def fake_get(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(web_scraper.requests, "get", fake_get)
    payload = json.loads(web_scraper.read_webpage("https://example.com"))

    assert payload["ok"] is False
    assert payload["content"] == ""
    assert "失败" in payload["error"]


def test_wikipedia_search_success(monkeypatch):
    def fake_get(*args, **kwargs):
        return DummyResponse("")

    monkeypatch.setattr(wikipedia_tool.requests, "get", fake_get)
    payload = json.loads(wikipedia_tool.wikipedia_search("python"))

    assert payload["ok"] is True
    assert payload["meta"]["result_count"] == 1
    assert "Python" in payload["content"]


def test_wikipedia_search_failure(monkeypatch):
    def fake_get(*args, **kwargs):
        raise RuntimeError("timeout")

    monkeypatch.setattr(wikipedia_tool.requests, "get", fake_get)
    payload = json.loads(wikipedia_tool.wikipedia_search("python"))

    assert payload["ok"] is False
    assert payload["content"] == ""
