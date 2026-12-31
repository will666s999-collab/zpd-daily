#!/usr/bin/env python3
"""
每日认知拓展文章全自动生成脚本（零第三方依赖，仅使用 Python 标准库）
由 GitHub Actions 每天定时运行：
1. 读取现有 articles.json 避免重复主题
2. 调用 Gemini API（启用 Google Search 联网核实来源）生成最新一期 ZPD 文章
3. 校验结构并追加保存回 articles.json
"""
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

ARTICLES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "articles.json")
API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()


def load_articles():
    with open(ARTICLES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_prompt(existing_articles, next_day_num, today_str):
    covered = "\n".join(
        f"- {a.get('day')} ({a.get('date')}): {a.get('title')} [{a.get('domain')}]"
        for a in existing_articles
    )
    return f"""请基于维果茨基的「最近发展区（ZPD）」理论，为一位具备扎实投资风控经验、熟悉 AI 效率工具与内容创作、偏好坦诚直接不迎合风格的读者，撰写第 {next_day_num} 期（Day {next_day_num}，日期 {today_str}）拓展认知边界的深度文章。

【已分享过的往期主题（严禁重复或高度相似）】
{covered}

【内容与难度硬性规范】
1. 严格控制专业术语密度：每篇只引入 1–2 个核心新概念，必须先用生活化的大白话和具体比喻讲透，再提概念名称。
2. 严禁数学公式和数学计算题：正文和末尾 3 道检验题均不得出现数学公式或计算题。
3. 跨学科与真实性：结合 2 个以上跨学科真实案例、历史或学术研究，使用搜索核实并附上 3–4 条真实、可访问的权威参考来源及有效 https 链接。
4. 犀利反问：结尾结合投资决策、职业发展、AI 工作流或日常习惯，提出戳中思维盲点的反问。
5. 3 道非开放性检验题：侧重概念判断、逻辑辨析或情景应用，每题有清晰可核对的判断逻辑。

【输出格式（必须严格返回纯 JSON 对象，不要包含 Markdown 代码块包裹）】
{{
  "id": "day-{next_day_num}",
  "day": "Day {next_day_num}",
  "date": "{today_str}",
  "domain": "学科1 · 学科2 · 学科3",
  "title": "主标题：副标题（抓人且直击反直觉核心）",
  "zpd": "2句话说明今日最近发展区定位",
  "defaultMastered": false,
  "blocks": [
    {{ "type": "h3", "text": "一、小节标题" }},
    {{ "type": "p", "text": "正文段落..." }},
    {{ "type": "blockquote", "text": "核心金句或原典引述" }},
    {{ "type": "ul", "items": ["要点1", "要点2"] }}
  ],
  "refs": [
    {{ "title": "作者/机构 (年份), 文献或报告标题", "url": "https://..." }}
  ],
  "quizzes": [
    "第1题（概念判断）...",
    "第2题（逻辑辨析）...",
    "第3题（情景应用）..."
  ]
}}
"""


def call_gemini(prompt):
    if not API_KEY:
        raise RuntimeError("未检测到环境变量 GEMINI_API_KEY，请在 GitHub 仓库 Secrets 中配置。")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {
            "temperature": 0.7,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_text = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API 请求失败 ({e.code}): {err_text}") from e

    candidates = body.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini API 未返回候选内容: {body}")
    parts = candidates[0].get("content", {}).get("parts", [])
    raw_text = "".join(p.get("text", "") for p in parts).strip()

    # Strip optional markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw_text, re.S)
    if fence_match:
        raw_text = fence_match.group(1)
    else:
        first_brace = raw_text.find("{")
        last_brace = raw_text.rfind("}")
        if first_brace != -1 and last_brace != -1:
            raw_text = raw_text[first_brace : last_brace + 1]

    return json.loads(raw_text)


def validate_article(article, next_day_num, today_str):
    required = ["title", "domain", "zpd", "blocks", "refs", "quizzes"]
    for k in required:
        if not article.get(k):
            raise ValueError(f"生成结果缺少必要字段: {k}")
    article["id"] = f"day-{next_day_num}"
    article["day"] = f"Day {next_day_num}"
    article["date"] = today_str
    article["defaultMastered"] = False
    if len(article["quizzes"]) < 3:
        raise ValueError("检验题数量不足 3 道")
    return article


def main():
    articles = load_articles()
    # Use UTC+8 (Beijing Time) / UTC+9 date cleanly
    tz_offset = int(os.environ.get("TZ_OFFSET_HOURS", "9"))
    today_str = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=tz_offset)).strftime("%Y-%m-%d")

    if articles and articles[-1].get("date") == today_str:
        print(f"今日 ({today_str}) 文章已存在，跳过重复生成。")
        return

    next_day_num = len(articles) + 1
    print(f"正在生成 Day {next_day_num} ({today_str}) ...")
    prompt = build_prompt(articles, next_day_num, today_str)
    new_article = validate_article(call_gemini(prompt), next_day_num, today_str)

    articles.append(new_article)
    with open(ARTICLES_PATH, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    print(f"成功追加 {new_article['day']}: {new_article['title']}")


if __name__ == "__main__":
    main()
