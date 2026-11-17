# MarketDawn (破晓) - All-Day Stock Market News

## Skill Description

Determines automatically, based on the current time, whether to generate an A-share morning report, midday review, or closing report. Fetches real-time market data from 东方财富 by opening web pages in a browser, ensuring the data is authentic and reliable. Supports trading-day detection, modular news fetching, and WeChat-friendly output formatting. Designed for investors.

## Use Cases

- Quickly catch up on overnight overseas markets and today's strategy before the open
- Check the half-day market and sector performance after the morning close
- Get a full-day review, the Dragon-Tiger list, and the next-day outlook after the close
- View real-time indices, advancers/decliners counts, and sector rankings
- Generate a "Weekend Special Edition" digest during non-trading hours

## Execution Flow

### Step 0: Initialization

Get the current time and determine the report type:

| Time Window | Report Type |
|--------|----------|
| 06:00-09:15 | Morning report |
| 11:30-13:00 | Midday review |
| 15:00-23:00 | Closing report |

Check whether it is a trading day (excluding weekends and statutory holidays). If it is not a trading day, notify the user, who may choose to generate a "Weekend Special Edition".

### Step 1: Real-Time Market Data Fetching (Web Pages Required)

**Iron rule: all market data must be fetched in real time by opening 东方财富 pages in a browser; never rely on memory or APIs.**

Pages that must be opened:

| Page | URL | Data |
|------|-----|------|
| Shanghai Composite Index details | `quote.eastmoney.com/zs000001.html` | Index, advancers/decliners, turnover |
| Shenzhen Component Index details | `quote.eastmoney.com/zs399001.html` | Index, advancers/decliners, turnover |
| ChiNext details | `quote.eastmoney.com/zs399006.html` | Index, advancers/decliners |
| Sector rankings | `quote.eastmoney.com/center/boardrank.html` | Sector gainers/losers ranking |
| Capital flow | `data.eastmoney.com/zjlx/dpzjlx.html` | Northbound/main capital |

**Advancers/decliners counting rule**: the Shanghai Composite includes the STAR Market and the Shenzhen Component includes ChiNext; never double-count them, which would distort the totals.

### Step 2: News Fetching

Search the news sources in parallel; keywords must include today's date.

**Iron rule**: search keywords without a date = invalid search. News older than 24 hours = wastepaper.

### Step 3-5: Report Generation

Based on the report type determined in Step 0, generate the corresponding content:

| Type | Key Content |
|------|---------|
| Morning report | Overnight overseas markets, today's strategy, industry outlook |
| Midday review | Morning session, sector movements, afternoon outlook |
| Closing report | Full-day review, market heat star map, Dragon-Tiger list, next-day outlook |

### Step 6: Formatted Output

Output in a WeChat-friendly format (HTML/Markdown), suitable for reading on mobile.

## Dependent Skills

- A browser (Edge/Chrome/Chromium), used to open web pages and fetch real-time data
- Web search capability, used to fetch news

## Outputs

1. **Market report**: morning report / midday review / closing report (Markdown + HTML dual format)
2. **Market heatmap**: star-map analysis of the overall market
3. **News digest**: roundup of key news from the past 24 hours

## Notes

1. **Always open web pages for real-time data**; never trust any API endpoint or second-hand information
2. Search keywords must include today's date to guarantee news timeliness
3. When data is uncertain, write less rather than fabricate — never make things up
4. Never double-count advancers/decliners (Shanghai includes the STAR Market; Shenzhen includes ChiNext)
5. Never mix web links into the data report when extracting data
6. Always detect trading days; never force-generate a regular report on non-trading days
