import os, requests
from datetime import datetime, timezone

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
CHAT_ID = os.environ.get("CHAT_ID") 
# -----------------

def get_data():
    """Получает цену SOL во всех валютах сразу"""
    url = "https://api.coingecko.com/api/v3/simple/price"
    # Запрашиваем все нужные валюты сразу
    currencies = "usd,rub,aed,bhd,egp,jod,kwd,sar,qar,inr,ils,kes,omr," \
                 "aud,hkd,jpy,krw,nzd,twd,vnd,idr,cny,sgd,myr,php,thb," \
                 "byn,uah,eur,amd,gbp,azn,kzt,chf,czk,try,kgs,gel," \
                 "brl,ars,clp,cop,crc,mxn,cad"
    
    params = {
        "ids": "solana",
        "vs_currencies": currencies,
        "include_24hr_change": "true"
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()["solana"]
    except Exception as e:
        print(f"Ошибка API: {e}")
        return None

def fmt_price(price, code):
    """
    Форматирование как на скрине TON:
    - Мелкие валюты (USD, EUR, RUB): 2 знака, точка как разделитель (72.37, 6 011.50)
    - Крупные валюты (KRW, IDR, VND): целые числа с пробелами (96 385 550)
    """
    if price is None: return "N/A"
    
    # Список валют, где цена обычно > 1000 и копеек не нужно
    large_units = ['KRW', 'IDR', 'VND', 'JPY', 'ARS', 'CLP', 'COP', 'CRC', 'HUF']
    
    if code in large_units:
        # Целое число с пробелами: 96 385 550
        return f"{int(price):,}".replace(",", " ")
    else:
        # Число с 2 знаками и пробелами в тысячах: 6 011.50 или 72.37
        # Python форматирование: {:,.2f} дает 6,011.50 -> заменяем запятую на пробел
        formatted = f"{price:,.2f}".replace(",", " ")
        return formatted

def build_message(d):
    if not d: return "❌ Ошибка получения данных"

    # Берем данные напрямую из API, ничего не перемножаем!
    usd = d.get("usd", 0)
    rub = d.get("rub", 0)
    chg = d.get("usd_24h_change", 0)
    
    arrow = "🟢" if chg >= 0 else "🔴"
    time_str = datetime.now(timezone.utc).strftime("%d.%m %H:%M UTC")

    msg = (f"<b>SOLANA PRICE</b>\n"
           f"<b>SOL: ${fmt_price(usd, 'USD')}</b>\n"
           f"💸 {fmt_price(rub, 'RUB')} ₽\n"
           f"📊 24ч: {chg:+.2f}%\n"
           f"🕒 {time_str}\n\n")

    # Группировка валют (флаги + коды)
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
        left_col = []
        right_col = []
        
        for i, (flag, code) in enumerate(items):
            # Берем готовую цену из API по ключу валюты (например, d['aed'])
            price = d.get(code.lower())
            if price is None: continue
            
            val_str = fmt_price(price, code)
            line = f"{flag} {code}: {val_str}"
            
            if i % 2 == 0:
                left_col.append(line)
            else:
                right_col.append(line)
        
        # Склеиваем две колонки
        max_len = max(len(left_col), len(right_col))
        for i in range(max_len):
            l = left_col[i] if i < len(left_col) else ""
            r = right_col[i] if i < len(right_col) else ""
            # 4 пробела между колонками для визуального разделения
            msg += f"{l}    {r}\n" if r else f"{l}\n"
            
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
