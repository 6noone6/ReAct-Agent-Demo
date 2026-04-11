import json
import requests
from bs4 import BeautifulSoup


def read_webpage(url: str) -> str:
    """抓取网页并返回结构化结果(JSON字符串)。

    返回协议：
    {
      "ok": bool,
      "error": str | null,
      "content": str,
      "meta": {"source_url": str, ...}
    }
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10, allow_redirects=True)
        response.raise_for_status()

        if not response.encoding:
            response.encoding = response.apparent_encoding or "utf-8"

        soup = BeautifulSoup(response.text, "html.parser")
        for script in soup(["script", "style"]):
            script.extract()

        lines = [line.strip() for line in soup.get_text(separator="\n").splitlines()]
        lines = [line for line in lines if line]
        text = "\n".join(lines)
        content = text[:2000]

        return json.dumps(
            {
                "ok": True,
                "error": None,
                "content": content,
                "meta": {
                    "source_url": response.url,
                    "status_code": response.status_code,
                    "content_length": len(content),
                },
            },
            ensure_ascii=False,
        )

    except Exception as e:
        return json.dumps(
            {
                "ok": False,
                "error": f"网页抓取失败: {e}",
                "content": "",
                "meta": {"source_url": url},
            },
            ensure_ascii=False,
        )
