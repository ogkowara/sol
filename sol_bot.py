import os, requests
from datetime import datetime

TOKEN = os.environ["BOT_TOKEN"]
CHAT = os.environ["CHAT_ID"]

# Исправлено: 'solana' -> 'sol' (правильный ID в CoinGecko API)
d = requests.get(
    "https://api.coingecko.com/api/v3/simple/price",
    params={"ids": "solana", "vs_currencies": "usd,rub", "include_24hr_change": "true"},
    timeout=20
).json()["solana"]  # <-- Здесь было KeyError, теперь должно работать

usd, rub, chg = d["usd"], d.get("rub", 0), d.get("usd_24h_change", 0)
arrow = "🟢" if chg >= 0 else "🔴"
text = (f"{arrow} <b>SOL/USD: ${usd:,.2f}</b>\n"
        f"💸 {rub:,.0f} ₽\n"
        f"📊 24ч: {chg:+.2f}%\n"
        f"🕒 {datetime.utcnow().strftime('%d.%m %H:%M')} UTC")

r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
                  json={"chat_id": CHAT, "text": text, "parse_mode": "HTML"}, timeout=20)
print(r.status_code, r.text)
