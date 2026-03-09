# Vantage Brief 📊

An automated financial intelligence pipeline that delivers a **Morning Pulse** and **Evening Recap** to your Telegram — covering equities, futures, FX, rates, commodities, crypto, and top financial headlines.

Runs on a schedule via **GitHub Actions**. No server required.

---

## What it does

| Brief | Schedule (Athens / UTC) | Coverage |
|-------|--------------------------|----------|
| 🌅 Morning Pulse | 09:00 EEST / 07:00 UTC (weekdays) | Overnight news + full market snapshot |
| 🌙 Evening Recap | 23:30 EEST / 21:30 UTC (weekdays) | Day's news + closing prices |

**Market data includes:**
- S&P 500, Nasdaq, Dow Jones, VIX
- STOXX 600, Nikkei, HSCEI, KOSPI
- S&P 500 E-mini & Nasdaq E-mini futures
- EUR/USD, DXY, USD/JPY
- US 10Y & 2Y yields, Bund 10Y (basis point changes)
- Gold, Silver, WTI crude
- BTC, ETH
- Best/worst GICS sector (all 11 SPDR ETFs)
- Top MAG7 performer (AAPL, MSFT, NVDA, GOOGL, AMZN, META, TSLA)

**Headlines** via NewsAPI (free tier) or Reuters RSS fallback.

---

## Setup

### 1. Fork this repo

### 2. Create a Telegram bot
1. Open Telegram → search **@BotFather**
2. Send `/newbot` → follow prompts → copy the **bot token**
3. Send your bot a message, then run:
```bash
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates"
```
Copy your `chat_id` from the response.

### 3. Get a NewsAPI key (optional but recommended)
Sign up free at [newsapi.org](https://newsapi.org) — 500 requests/day on free tier.

### 4. Add GitHub Secrets
Go to your repo → **Settings → Secrets and variables → Actions → New repository secret**

| Secret | Value |
|--------|-------|
| `TELEGRAM_BOT_TOKEN` | Your bot token from BotFather |
| `TELEGRAM_CHAT_ID` | Your Telegram chat/user ID |
| `NEWSAPI_KEY` | Your NewsAPI key (optional) |

### 5. Enable GitHub Actions
Go to **Actions** tab in your repo → enable workflows if prompted.

The schedule kicks in automatically. You can also trigger manually via **Actions → Morning Pulse / Evening Recap → Run workflow**.

---

## Local development

```bash
# Clone and set up
git clone https://github.com/yourusername/vantage-brief.git
cd vantage-brief
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Copy and fill in your env vars
cp .env.example .env

# Dry run (prints brief, doesn't send)
python main.py --brief morning --dry-run
python main.py --brief evening --dry-run

# Actually send
python main.py --brief morning
```

## Run tests

```bash
pytest tests/ -v
```

---

## Project structure

```
vantage-brief/
├── .github/workflows/
│   ├── morning_brief.yml     # Cron: 07:00 UTC weekdays
│   └── evening_recap.yml     # Cron: 21:30 UTC weekdays
├── src/
│   ├── market_data.py        # yfinance price fetching
│   ├── news_scraper.py       # NewsAPI + Reuters RSS
│   ├── brief_formatter.py    # Telegram message formatting
│   └── telegram_sender.py    # Telegram Bot API delivery
├── tests/
│   ├── test_market_data.py
│   └── test_formatter.py
├── main.py                   # Pipeline entry point
├── requirements.txt
├── .env.example
└── README.md
```

---

## Tech stack

| Tool | Purpose |
|------|---------|
| [yfinance](https://github.com/ranaroussi/yfinance) | Market data (equities, FX, rates, commodities, crypto) |
| [NewsAPI](https://newsapi.org) | Financial headlines |
| [Telegram Bot API](https://core.telegram.org/bots/api) | Message delivery |
| [GitHub Actions](https://docs.github.com/en/actions) | Scheduled execution |
| [pytest](https://pytest.org) | Unit tests |

---

## License

MIT
