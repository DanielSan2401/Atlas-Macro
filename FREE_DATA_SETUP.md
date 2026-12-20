# Free public-data setup for ATLAS

**No second paid market-data subscription is needed for economic research.** TradingView remains your live-price screen. ATLAS uses official economic data.

## Required: free FRED key

The old public FRED graph CSV download has been returning HTTP 403 since December 2026. ATLAS has been changed to use FRED's documented API instead, which requires a free personal API key.

1. Open **https://fredaccount.stlouisfed.org/apikeys**. Create/sign into your FRED account and request an API key. Register the purpose as personal macroeconomic research.
2. Open **https://github.com/DanielSan2401/Atlas-Macro/settings/secrets/actions**.
3. Click **New repository secret**, enter exact name **FRED_API_KEY**, and paste the key into the encrypted secret field. Never paste it into code, screenshots, the public website, or this chat.
4. Open **https://github.com/DanielSan2401/Atlas-Macro/actions/workflows/refresh.yml**. Use **Run workflow** on branch `main`.
5. When the run finishes, open **https://danielsan2401.github.io/Atlas-Macro/**, press Ctrl+F5 and check **Sources**. A correctly configured FRED key allows the 40+ official FRED series to refresh and validates each observation's identity, arithmetic, freshness, and period.
6. Compare an important figure (e.g. NFP) against the **original government release** before using it for decisions.

The system has a free **BLS direct** fallback for four reference series: employment level (converted into monthly job change), unemployment rate, seasonally adjusted headline CPI index (converted to YoY if a prior-year level exists), and seasonally adjusted core CPI index (converted similarly). BLS data is accurately labelled as the **direct source**, not double-counted as an independent verification of FRED.

## What is and is not part of this build

- **44 official macro indicators:** inflation, yields, real rates, liquidity, credit, growth, and relevant cash benchmarks from FRED / original official sources.
- **Trailing 12 months of economic releases** measured from the present day, not stale last-observation dates.
- **Fed Speak:** source-linked official Board and New York Fed speeches; prior-meeting-cycle statements marked historical. Links to other regional banks for manual research; those regional sources are not comprehensively auto-collected.
- **Fed policy:** qualitative interpretation of remarks, not a prediction of the next meeting or a licensed CME FedWatch probability.
- **Market prices:** remain in paid TradingView, outside the ATLAS data collector. Eight broken ETF proxy feeds have been removed.
- **Yahoo Finance:** optional manual comparison link; not scraped, auto-collected, or republished. Yahoo does not provide this project with an authorised general purpose macro data API.
- **Phone notifications:** only when you separately add Telegram bot/chat secrets in GitHub Actions. Checks run four times daily, may be late, and are NOT instant newswire notifications.
- **History:** point-in-time snapshots are retained in ATLAS; revisions and government publication delays are possible.

This product uses FRED data and is not endorsed or certified by the Federal Reserve Bank of St. Louis. Check the licence/attribution terms of each source before commercial distribution.
