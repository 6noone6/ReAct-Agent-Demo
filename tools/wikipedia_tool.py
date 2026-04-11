import requests
import json


def wikipedia_search(keyword: str) -> str:
    """在维基百科搜索关键词，返回结构化结果(JSON字符串)。

    返回协议与 read_webpage 保持一致：ok/error/content/meta。
    """
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        'action': 'query',
        'format': 'json',
        'list': 'search',
        'srsearch': keyword
    }
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        # 检查网络请求是否成功，失败会抛出异常
        r.raise_for_status()
        data = r.json()

        result = []
        for item in data.get('query', {}).get('search', [])[:2]:
            title = item.get('title', '无标题')
            snippet = item.get('snippet', '无摘要')
            snippet = snippet.replace('<span class="searchmatch">', '').replace('</span>', '')
            result.append(f"【标题】：{title}\n【摘要】：{snippet}")
        if not result:
            return json.dumps(
                {
                    "ok": True,
                    "error": None,
                    "content": f"没有找到关于'{keyword}'的内容。",
                    "meta": {"keyword": keyword, "result_count": 0, "source_url": url},
                },
                ensure_ascii=False,
            )

        return json.dumps(
            {
                "ok": True,
                "error": None,
                "content": "\n---\n".join(result),
                "meta": {"keyword": keyword, "result_count": len(result), "source_url": url},
            },
            ensure_ascii=False,
        )
    except Exception as e:
        return json.dumps(
            {
                "ok": False,
                "error": f"维基百科搜索失败：{e}",
                "content": "",
                "meta": {"keyword": keyword, "source_url": url},
            },
            ensure_ascii=False,
        )
