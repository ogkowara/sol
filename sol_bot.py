import os, requests
from datetime import datetime, timezone

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID") 
# -----------------

def get_data():
    """Получает цену SOL и курсы валют одним запросом"""
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {
        "ids": "solana",
        "vs_currencies": "usd,rub,aed,bhd,egp,jod,kwd,sar,qar,inr,ils,kes,omr,"
                         "aud,hkd,jpy,krw,nzd,twd,vnd,idr,cny,sgd,myr,php,thb,"
                         "byn,uah,eur,amd,gbp,azn,kzt,chf,czk,try,kgs,gel,"
                         "brl,ars,clp,cop,crc,mxn,cad",
        "include_24hr_change": "true"
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()["solana"]
    except Exception as e:
        print(f"Ошибка API: {e}")
        return None

def fmt(price):
    """Красивое форматирование цены с пробелами вместо запятых"""
    if price >= 1000:
        return f"{price:,.0f}".replace(",", " ")
    elif price >= 1:
        return f"{price:.2f}"
    else:
        return f"{price:.4f}"

def build_message(d):
    if not d: return "❌ Ошибка получения данных"

    usd = d["usd"]
    rub = d.get("rub", 0)
    chg = d.get("usd_24h_change", 0)
    arrow = "🟢" if chg >= 0 else "🔴"
    time_str = datetime.now(timezone.utc).strftime("%d.%m %H:%M UTC")

    msg = (f"<b>SOLANA PRICE</b>\n"
           f"<b>SOL: ${fmt(usd)}</b>\n"
           f"💸 {fmt(rub)} ₽\n"
           f"📊 24ч: {chg:+.2f}%\n"
           f"🕒 {time_str}\n\n")

    # Группировка валют как на скрине (флаги + коды)
    groups = {
        "Africa, Middle East, and India": [
            ("🇦🇪","AED"), ("🇶🇦","QAR"), ("🇧🇭","BHD"), ("🇮🇳","INR"),
            ("🇪🇬","EGP"), ("🇮🇱","ILS"), ("🇯🇴","JOD"), ("🇰🇪","KES"),
            ("🇰🇼","KWD"), ("🇴🇲","OMR"), ("🇸🇦","SAR")
        ],
        "Asia Pacific": [
            ("🇦🇺","AUD"), ("🇮🇩","IDR"), ("🇭🇰","HKD"), ("🇨🇳","CNY"),
            ("🇯🇵","JPY"), ("🇸🇬","SGD"), ("🇰🇷","KRW"), ("🇲🇾","MYR"),
            ("🇳🇿","NZD"), ("🇵🇭","PHP"), ("🇹🇼","TWD"), ("🇹🇭","THB"), ("🇻🇳","VND")
        ],
        "Europe": [
            ("🇷🇺","RUB"), ("🇧🇾","BYN"), ("🇺🇦","UAH"), ("🇦🇲","AMD"),
            ("🇪🇺","EUR"), ("🇦🇿","AZN"), ("🇬🇧","GBP"), ("🇰🇿","KZT"),
            ("🇨🇭","CHF"), ("🇨🇿","CZK"), ("🇹🇷","TRY"), ("🇰🇬","KGS"), ("🇬🇪","GEL")
        ],
        "Latin America": [
            ("🇧🇷","BRL"), ("🇦🇷","ARS"), ("🇨🇱","CLP"), ("🇨🇴","COP"),
            ("🇨🇷","CRC"), ("🇲🇽","MXN")
        ],
        "North America": [
            ("🇺🇸","USD"), ("🇨🇦","CAD")
        ]
    }

    for region, items in groups.items():
        msg += f"<b>{region}</b>\n"
        left, right = [], []
        for i, (flag, code) in enumerate(items):
            rate = d.get(code.lower(), 0)
            if not rate: continue
            price = usd * rate
            line = f"{flag} {code}: {fmt(price)}"
            (left if i % 2 == 0 else right).append(line)
        
        max_len = max(len(left), len(right))
        for i in range(max_len):
            l = left[i] if i < len(left) else ""
            r = right[i] if i < len(right) else ""
            msg += f"{l:<25}{r}\n" if r else f"{l}\n"
        msg += "\n"

    msg += "@solanacost"
    return msg

def send(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={
        "chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"
    }, timeout=10)
    print(r.status_code, r.text[:200])

if __name__ == "__main__":
    data = get_data()
    msg = build_message(data)
    send(msg)
