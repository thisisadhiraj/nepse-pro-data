import json
import os
from datetime import datetime, timezone, timedelta
import requests
from bs4 import BeautifulSoup
import feedparser

os.makedirs("data", exist_ok=True)
NPT = timezone(timedelta(hours=5, minutes=45))
now_str = datetime.now(NPT).strftime("%Y/%m/%d %H:%M:%S")
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"}

def fetch_live_fallback():
    stocks = []
    try:
        r = requests.get("https://merolagani.com", headers=HEADERS, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        table = soup.select_one("table.table-hover")
        if table:
            for row in table.select("tbody tr"):
                cols = [c.get_text(strip=True).replace(",", "") for c in row.find_all("td")]
                if len(cols) >= 9:
                    stocks.append({
                        "symbol": cols[0],
                        "ltp": float(cols[1] or 0),
                        "pctChange": float(cols[2] or 0),
                        "open": float(cols[3] or 0),
                        "high": float(cols[4] or 0),
                        "low": float(cols[5] or 0),
                        "qty": int(float(cols[6] or 0)),
                        "pClose": float(cols[7] or 0),
                        "diff": float(cols[8] or 0)
                    })
    except Exception as e:
        print("Live fallback error:", e)
    with open("data/live_fallback.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": now_str, "stocks": stocks}, f, ensure_ascii=False)

def fetch_opportunities():
    items = []
    sources = [
        ("IPO", "https://sharesansar.com"),
        ("Auction", "https://sharesansar.com"),
        ("Right/Dividend", "https://sharesansar.com"),
        ("Bonds", "https://sharesansar.com")
    ]
    for category, url in sources:
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.select(".featured-news-list h4 a, .news-list h4 a")[:8]:
                title = a.get_text(strip=True)
                link = a.get("href", "")
                if not link.startswith("http"):
                    link = "https://sharesansar.com" + link
                items.append({
                    "category": category,
                    "company": title,
                    "shareType": category,
                    "units": "See Notice",
                    "issueFrom": now_str[:10],
                    "issueTo": "Check Notice",
                    "issueManager": "NEPSE / CDSC",
                    "status": "Open",
                    "url": link
                })
        except Exception as e:
            print(f"Opportunity error ({category}):", e)
    with open("data/opportunities.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": now_str, "opportunities": items}, f, ensure_ascii=False)

def fetch_news():
    articles = []
    rss_feeds = [
        ("Nepse Alpha", "https://nepsealpha.com"),
        ("Money Mitra", "https://moneymitra.com"),
        ("Chukul", "https://chukul.com"),
        ("NepaliPaisa", "https://nepalipaisa.com")
    ]
    for source_name, feed_url in rss_feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:8]:
                summary = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(strip=True)[:160]
                articles.append({
                    "source": source_name,
                    "title": entry.get("title", "").strip(),
                    "summary": summary or "Tap to read full market coverage.",
                    "published_at": entry.get("published", now_str),
                    "url": entry.get("link", "")
                })
        except Exception as e:
            print(f"RSS error ({source_name}):", e)

    html_portals = [
        ("Merolagani", "https://merolagani.com", "https://merolagani.com", ".media-title a"),
        ("ShareSansar", "https://sharesansar.com", "https://sharesansar.com", ".featured-news-list h4 a")
    ]
    for source_name, page_url, base_url, selector in html_portals:
        try:
            r = requests.get(page_url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            for a in soup.select(selector)[:8]:
                link = a.get("href", "")
                if link and not link.startswith("http"):
                    link = base_url + link
                articles.append({
                    "source": source_name,
                    "title": a.get_text(strip=True),
                    "summary": f"Latest stock market update from {source_name}.",
                    "published_at": now_str,
                    "url": link
                })
        except Exception as e:
            print(f"HTML news error ({source_name}):", e)

    with open("data/news_feed.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": now_str, "articles": articles}, f, ensure_ascii=False)

if __name__ == "__main__":
    fetch_live_fallback()
    fetch_opportunities()
    fetch_news()
