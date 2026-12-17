import xml.etree.ElementTree as ET
import requests

# ================= 使用者設定區 =================
TELEGRAM_BOT_TOKEN = "9019009501:AAFHxl8FuGXmlbuXmqYTSMB0avLCjaYLeYU"
TELEGRAM_CHAT_ID = "8824190005"

# 指定地點（預設台北市區附近，可依需求修改經緯度與名稱）
LOCATION_NAME = "台北"
LATITUDE = 25.0330
LONGITUDE = 121.5654
RAIN_THRESHOLD = 60  # 降雨機率超過 60% 才提醒帶傘
# ================================================


def send_telegram_message(text: str) -> None:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
    }
    resp = requests.post(url, json=payload, timeout=20)
    resp.raise_for_status()


def get_rain_alert() -> str | None:
    """取得指定地點今日最高降雨機率，超過 60% 回傳帶傘通知文字，否則回傳 None。"""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "daily": "precipitation_probability_max",
        "timezone": "Asia/Taipei",
        "forecast_days": 1,
    }
    resp = requests.get(url, params=params, timeout=20)
    resp.raise_for_status()
    data = resp.json()

    dates = data.get("daily", {}).get("time", [])
    probs = data.get("daily", {}).get("precipitation_probability_max", [])

    if not dates or not probs or probs[0] is None:
        return f"【{LOCATION_NAME}降雨查詢】目前無法取得今日降雨機率資料。"

    today = dates[0]
    max_prob = probs[0]

    if max_prob > RAIN_THRESHOLD:
        return (
            f"☔ 帶傘通知（{LOCATION_NAME}｜{today}）\n"
            f"今日最高降雨機率為 {max_prob}%（超過 {RAIN_THRESHOLD}%），出門記得帶傘！"
        )
    return None


def get_closure_info() -> str:
    """取得台灣天然災害停止上班、停止上課最新訊息。"""
    rss_url = "https://alerts.ncdr.nat.gov.tw/RssAtomFeed.ashx?AlertType=33"
    resp = requests.get(rss_url, timeout=20)
    resp.raise_for_status()

    root = ET.fromstring(resp.content)
    ns = {"atom": "http://www.w3.org/2005/Atom"}

    entries = root.findall("atom:entry", ns)
    if not entries:
        entries = root.findall(".//item")

    if not entries:
        return "📢 台灣停班停課訊息：目前無最新停止上班、停止上課公告。"

    lines = ["📢 台灣停班停課最新訊息："]
    for entry in entries[:5]:
        title_el = entry.find("atom:title", ns) if entry.find("atom:title", ns) is not None else entry.find("title")
        updated_el = entry.find("atom:updated", ns) if entry.find("atom:updated", ns) is not None else entry.find("pubDate")

        title = (title_el.text or "").strip() if title_el is not None else "無標題"
        updated = (updated_el.text or "").strip() if updated_el is not None else ""

        if updated:
            lines.append(f"• {title}（{updated}）")
        else:
            lines.append(f"• {title}")

    return "\n".join(lines)


def main() -> None:
    messages = []

    rain_msg = get_rain_alert()
    if rain_msg:
        messages.append(rain_msg)

    closure_msg = get_closure_info()
    messages.append(closure_msg)

    final_text = "\n\n".join(messages)
    send_telegram_message(final_text)
    print("已成功傳送 Telegram 通知：")
    print(final_text)


if __name__ == "__main__":
    main()
