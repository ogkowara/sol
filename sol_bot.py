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

def smart_fmt(price, code):
    """Умное форматирование: для крупных валют без копеек, для остальных - с точностью"""
    # Валюты, где цена всегда большая (тысячи/миллионы)
    large_currencies = ['KRW', 'IDR', 'VND', 'JPY', 'ARS', 'CLP', 'COP', 'CRC']
    
    if code in large_currencies:
        # Формат: 96 385 550 (целое число с пробелами)
        return f"{int(price):,}".replace(",", " ")
    else:
        # Формат: 6 011.50 или 72.37 (с двумя знаками и пробелами в тысячах)
        formatted = f"{price:,.2f}".replace(",", " ")
        # Убираем лишние нули если нужно, но оставляем .00 для красоты таблицы
        return formatted

def build_message(d):
    if not d: return "❌ Ошибка получения данных"

    usd = d["usd"]
    rub = d.get("rub", 0)
    chg = d.get("usd_24h_change", 0)
    arrow = "🟢" if chg >= 0 else "🔴"
    time_str = datetime.now(timezone.utc).strftime("%d.%m %H:%M UTC")

    # Заголовок обычным текстом
    msg = (f"<b>SOLANA PRICE</b>\n"
           f"<b>SOL: ${smart_fmt(usd, 'USD')}</b>\n"
           f"💸 {smart_fmt(rub, 'RUB')} ₽\n"
           f"📊 24ч: {chg:+.2f}%\n"
           f"🕒 {time_str}\n\n")

    # Группировка валют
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
        
        # Сначала формируем строки для левой и правой колонки
        for i, (flag, code) in enumerate(items):
            rate = d.get(code.lower(), 0)
            if not rate: continue
            
            price_in_currency = usd * rate
            val_str = smart_fmt(price_in_currency, code)
            line = f"{flag} {code}: {val_str}"
            
            if i % 2 == 0:
                left.append(line)
            else:
                right.append(line)
        
        # Теперь склеиваем их в таблицу
        # Используем фиксированную ширину для левой колонки, чтобы правая начиналась ровно
        # Но так как эмодзи имеют разную ширину в разных шрифтах, лучше использовать табуляцию или просто перенос
        # Для Telegram лучше всего работает вариант "две строки" или "моноширинный блок"
        # Сделаем аккуратный список с отступами
        
        max_len = max(len(left), len(right))
        for i in range(max_len):
            l = left[i] if i < len(left) else ""
            r = right[i] if i < len(right) else ""
            
            if r:
                # Пытаемся выровнять, но эмодзи ломают выравнивание в пропорциональных шрифтах
                # Поэтому просто ставим 4 пробела между колонками
                msg += f"{l}    {r}\n"
            else:
                msg += f"{l}\n"
                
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
