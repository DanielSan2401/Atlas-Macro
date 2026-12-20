# ATLAS — Personal Macro Intelligence Terminal

An interactive, Bloomberg-*style* **research** dashboard built to run on **GitHub Pages**, with public-data collection on **GitHub Actions**. It does not access Bloomberg data or provide live exchange futures quotations.

## Macro Desk — companion workflow for TradingView

Keep **TradingView** open for futures quotes, charts and execution. Use **ATLAS → Macro Desk** as a source-linked macro research and notification companion, not as a duplicate price terminal.

- **Before trading:** open Macro Desk; check newly detected economic periods, 12-month trend changes, latest source-linked Fed policy remarks, and data-health flags. Move to **Releases** for all monthly/weekly/quarterly history and **Fed Speak** for original remarks.
- **During the US session:** the scheduled collector checks public data at ~06:17, 13:47, 16:17 and 20:17 UTC. These are **scheduled checks, not realtime release alerts**; GitHub Actions may run late and official FRED publication may lag the release. TradingView remains your primary real-time market screen.
- **After the session:** open **Archive** to review captured vintages and **Macro Desk** to review source-linked events retained from the moment this feature was activated.
- **Truth-in-data:** new events record an observation period (not necessarily its publication time), actual value and its change relative to the previous period, **not** an economic surprise vs consensus. Fed stance classifications are provisional unless explicitly source-supported; coverage currently excludes most regional Reserve Banks.
- **History:** series histories come from their providers; the new event archive is **incremental from activation**, not an invented retroactive chronology.

### Optional phone notifications — Telegram

ATLAS can automatically notify you about (a) a newly received economic observation period, (b) newly indexed Fed speeches, and (c) significant numerical moves. It batches up to a few events per scheduled check and remembers sent IDs to avoid duplicating notifications.

**No bot credentials are configured automatically.** Without both credentials, the Macro Desk correctly shows `NOT CONFIGURED` and you will **not** get push alerts. To enable:

1. In Telegram, open the verified **@BotFather** bot and use `/newbot` to create an ATLAS bot. Keep the generated bot token private.
2. Open your new bot in Telegram and press **Start** or send a message.
3. Obtain your Telegram **chat ID** from Telegram's official Bot API `getUpdates` method after starting the bot. Do not paste your bot token into ATLAS, chat messages, public code or screenshots.
4. In your GitHub repository open **Settings → Secrets and variables → Actions → New repository secret**. Create `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`, each with its own private value.
5. Run **Actions → ATLAS macro data refresh → Run workflow**. Open Macro Desk and confirm that alerts show `CONFIGURED` in the latest published snapshot. New events after activation can trigger a message; if no release or speech is new, a test message is not automatically sent.

Settings and limitations: The dashboard is public, while Telegram bot credentials remain GitHub Actions secrets. The repository stores sent-event **IDs**, never tokens. Public published snapshots do not contain private chat identifiers. Telegram alerts reflect the **last successful scheduled check**, not breaking realtime market prices. You can revoke a bot token with @BotFather or delete the GitHub secrets to stop alerts.

## Free official-data upgrade — 20 December 2026

The old FRED graph download endpoint began returning 403 on scheduled refresh. ATLAS now uses the free official FRED API when its `FRED_API_KEY` GitHub Actions secret is configured, and directly queries BLS for a limited fallback. The eight broken ETF feeds were removed. Follow [FREE_DATA_SETUP.md](FREE_DATA_SETUP.md) before trusting new macro data. Yahoo Finance is a manual link, not an API feed.

## Data accuracy and automatic quality checks (December 2026)

Every scheduled refresh now runs a test suite before collection and applies a quality gate to **each of the 44 configured series**:

- Pin the exact provider and series ID; reject a mismatch or unsupported transform.
- Check numeric values, strict observation chronology, future dates, display units and broad plausibility bounds.
- Independently recalculate the most recent raw / month-on-month / year-on-year / annualised reading from its original data.
- Attempt independent confirmation of **PAYEMS** payroll levels and the derived monthly change against the **BLS CES0000000001 API**. If the two disagree, the affected reading is quarantined. If the BLS API is down, the value is explicitly labelled **single source / unverified**, not independently confirmed.
- Distinguish current, stale, missing derived-period, invalid and failed source states. Quarantined readings cannot appear as a valid value or generate market alerts.
- Record a per-indicator audit trail in `data/history.json` and diagnostics in `data/status.json`. The Sources screen lists every source, its observation date and audit status.

**Known availability gaps:** The eight broken Stooq ETF proxy feeds are no longer tracked by the macro-only configuration. FRED's free API requires a user-owned key; without it, only four direct BLS fallback series may be available. BLS news RSS can return 403 even if the direct data API works. If a prior-year inflation comparison month is missing, ATLAS flags the derived gap rather than relabelling an earlier release.

**Market distinction:** `SP500` is the delayed **S&P 500 cash index**, not the live CME **ES** contract; `NASDAQCOM` is Nasdaq Composite, not **NQ**. They can differ by both instrument and observation time. No current ES futures price is claimed. To compare contract-specific futures prices reliably, use a licensed CME market-data source or broker feed with the symbol, front-month/continuous-roll convention, quote timestamp and delay displayed.

**Limits:** Automated checks cannot guarantee perfect accuracy: most series are validated against one authoritative distributor (FRED), and revisions, source outages and delayed publications can occur. "Source checked" never means "independently verified" unless an independent match is explicitly recorded. GitHub Actions cannot deliver tick-by-tick market prices from a three-times-daily schedule.

## FinancialJuice / X live news: important differences

The dashboard's **Live Wire** tab renders FinancialJuice's publicly available `@financialjuice` X timeline through the **official X widget**. **You do not need an X API key** just to embed the public account timeline. ATLAS requests a provider-widget reload every five minutes while the Live Wire page is open. Its posts may update while the page remains open, but latency and accessibility are controlled by X, and browser privacy settings or sign-in walls may hide the embed. Use **Reload X feed** or open the source directly if blocked. This is an *external live-style timeline*, not a verified low-latency trading newswire; ATLAS does not scrape or archive X messages, nor does it generate trade alerts from them.

- Direct original news: <https://www.financialjuice.com/>
- Official FinancialJuice widget generator: <https://feed.financialjuice.com/widgets/get-widget.aspx> (availability and timing are provider-controlled; embedded widgets may have different delay from the dedicated service).
- FinancialJuice API: <https://beta.financialjuice.com/developers> — for a genuinely integrated push feed and programmable alerting you would need appropriate API access/licensing plus a **private streaming backend** (e.g. a secure worker or server). Never put an API key in public GitHub Pages JavaScript. A GitHub Actions cron run 3x daily does **not** provide intraday streaming.

## What is included

- **Intraday FinancialJuice X timeline** in a new **Live Wire** screen: external provider-rendered feed with a manual reload control and direct links to FinancialJuice’s news desk, widget generator and official developer API. The X embed may be blocked by privacy settings or require X access; it is not guaranteed low latency.
- **Fed Speak tracker** with dated, source-linked Board and NY Fed speeches, cautiously classified policy signals and links to the official FOMC calendar and CME FedWatch. These are not votes or probabilities.
- **Rolling 12-month economic release trend lab** with period-by-period readings and changes for monthly, weekly and quarterly measures. Observation dates and publication dates differ.
- **44 official macro and cash-benchmark indicators** across rates, inflation, growth, credit/volatility, liquidity, FX, commodities and US indices/ETF proxies.
- **Interactive time-series charts**, 1-month to all-time ranges, hover values, 1-week/1-month/3-month/1-year deltas, local CSV export, and plain-English explanations on hover or selection.
- **Market impact radar** for ES, NQ, RTY, YM, GC, SI, CL, DXY and the US 10-year yield. Directional chips are *conditional macro heuristics*, **not trade signals**.
- **Important-move alerts** based on changes versus the **previous published observation**, subject to frequency-aware staleness limits. These are **not news-release surprises** versus analyst consensus.
- **Official CFTC weekly futures positioning**, measured as non-commercial net contracts as a percentage of open interest where a matching legacy contract is found.
- **RSS news archive** from the Fed, BLS, ECB, Bank of England and Eurostat, plus Bloomberg Economics headlines. Headlines only; some feeds may be intermittent.
- **History preservation**: official FRED/BLS source histories + an append-only set of snapshots showing what the dashboard displayed at each scheduled collection, to retain vintages from activation onward.
- **Auto-refresh macro datasets 4 times a day** via GitHub Actions at `06:17`, `13:47`, `16:17`, and `20:17` **UTC** (times can be delayed by GitHub and don't adjust for BST). Official underlying data only refresh when their publishers release it.
- **Optional Telegram alerts** on newly detected HIGH-magnitude macro moves.

## Important distinction: preview vs live

When first opened, ATLAS displays a **clearly labelled synthetic UI preview**. The figures in preview mode are *invented illustrations*, not a claim about current rates, prices, economic releases or forecasts. The news feed and positioning panels remain empty rather than fabricating official releases. Running `refresh.py` replaces the preview with **genuine public observations**. See *Sources and limitations* below.

## Make it a permanently accessible web dashboard

You need a **GitHub account and a repository that supports GitHub Pages**. We cannot host it for you from a downloaded ZIP. Recommended setup:

1. Download/extract the complete `atlas_macro_terminal.zip` folder. Keep the hidden `.github/workflows/` directory, the `data/` folder and all root files.
2. Create a GitHub repository, for example `atlas-macro`. A public repository is the simplest free route. Upload/push the **contents** of this folder to the repository's default `main` branch (do not nest them within another folder). With Git installed, run from inside the extracted folder:

   ```bash
   git init
   git add .
   git commit -m "Install ATLAS macro terminal"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/atlas-macro.git
   git push -u origin main
   ```

   Alternatively use **GitHub Desktop** to publish the extracted project; make sure `.github/workflows/*.yml` is included. GitHub may request workflow permission or repository authentication.
3. Open GitHub → repository → **Settings → Pages → Build and deployment → Source → GitHub Actions**. Save.
4. Open **Actions → ATLAS macro data refresh → Run workflow → Run workflow**. The initial workflow downloads real public data, preserves it in `data/`, then publishes the updated static site. If actions are disabled, enable them in repository settings. If automated workflows cannot push, check **Settings → Actions → General → Workflow permissions** and repository rules; the workflow needs write access to its own `data/` files.
5. Your link appears in **Settings → Pages**, typically `https://YOUR_USERNAME.github.io/atlas-macro/`. Bookmark it on desktop and phone. Subsequent runs automatically fetch, archive, commit and redeploy; no computer needs to remain powered on.

**Note:** GitHub Actions cron is best-effort. A missed or delayed refresh is possible. The dashboard reports source/observation dates. Monitor the repository's Actions tab and the dashboard Sources screen for failures.

### Run manually on your computer

```bash
python -m pip install -r requirements.txt
python refresh.py
python -m http.server 8000
```

Open `http://localhost:8000` in your browser. You may also double-click `index.html` locally: it reads the generated `data/embedded.js`. Without the Python collector, a local file is a **static historical snapshot** and does not update itself.

### Optional: free FRED API key for a more resilient connection

The dashboard normally uses the public FRED graph CSV endpoint and needs no key. If FRED rate-limits automated graph downloads, create a **free personal FRED API key** at <https://fred.stlouisfed.org/docs/api/api_key.html> and store it in GitHub as an Actions repository secret named `FRED_API_KEY`. ATLAS now uses the official FRED JSON API as its primary source; the old CSV endpoint is no longer used. A free FRED API key must be supplied as a GitHub Actions secret. Individual indicator URLs remain available on the Sources and detail views.

### Optional: HIGH-magnitude macro push alerts through Telegram

1. Create your Telegram bot through Telegram's official **@BotFather** and obtain its token.
2. Obtain your chat ID by starting a conversation with the bot (you can use Telegram's official bot API `getUpdates`).
3. Add repository **Settings → Secrets and variables → Actions → New repository secret** entries named `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
4. Future successful refresh runs will send a message for **new** high-threshold moves only. `data/sent_notifications.json` stores notification IDs to reduce repeats.

No Telegram credentials are required to use the dashboard; you still get browser-visible alerts.

## How the alerts are calculated

A WATCH flag is raised when the **latest value minus previous valid observation** meets the indicator-specific absolute threshold in `config.json`. A HIGH flag is raised when the move is at least twice that threshold. Examples: 10Y Treasury yield movement 0.08 percentage points = **8 basis points** (WATCH), 10Y breakeven change 0.10 percentage points = **10 bp** (WATCH), and VIX index change 2 points = WATCH. Monthly releases compare to the **prior release observation** of the *displayed metric* (e.g. a change in the CPI year-on-year inflation rate).

The asset-impact heuristics (e.g. yields up → NQ often faces a valuation headwind) encode standard **conditional market mechanisms**. They cannot account for already-priced expectations, the cause of a move, funding trades, intraday positioning, policy context, or joint surprises. **Green does not mean buy and red does not mean sell.** For actual macro release trading you also need a trustworthy consensus calendar, real-time feeds, and measured surprises.

## Data model

| Data | Collection source | Historical changes | Typical schedule |
|---|---|---|---|
| US Treasuries, TIPS, breakevens, yield curve | Official Fed/H.15 and US Treasury series distributed via FRED | Daily yield changes, yield spreads | Trading days |
| CPI, PCE, PPI | BLS/BEA series distributed via FRED; YoY transformations calculated in script | Rates of inflation compared with prior releases | Monthly |
| Payrolls, jobless claims, unemployment, GDP, retail sales | BLS/BEA/DOL/Census data via FRED | Change vs prior observation | Weekly, monthly, quarterly |
| Fed balance sheet, RRP, TGA, M2, funding | Fed/NY Fed/Treasury series via FRED | Changes in reported balances | Daily–monthly |
| US credit spreads, VIX and financial conditions | ICE BofA/Cboe/Fed series distributed via FRED | Changes in spread/index | Daily–weekly |
| WTI, Brent, natural gas, copper | EIA/IMF data distributed via FRED | Daily/monthly changes | Daily–monthly |
| S&P 500, Nasdaq Composite, Dow | FRED cash market index series | End-of-day prices | Trading days |
| Live futures prices and ETF market data | TradingView (separate trading account) | Not collected by ATLAS | See your broker/chart |
| Futures positioning | CFTC official PRE Socrata API, `6dca-aqww` | Net non-commercial contracts / open interest | Weekly |
| Monetary policy and official statistics headlines | Official RSS + Bloomberg Economics RSS | Indexed headlines from the time collection begins | As published |

**Units and correctness:** Calculated CPI/PCE YoY uses reported index levels. Payroll change is in thousands of jobs. Fed assets/reserves and the TGA are converted from USD millions to USD billions, while RRP is already in USD billions. The broad USD index is **not** ICE DXY. Nasdaq Composite is **not** Nasdaq-100. GLD/SLV/UUP/USO/QQQ/IWM are **ETF proxies**, not GC/SI/DXY/CL/NQ/RTY futures settlements. EIA spot WTI is **not** CL's front-month future. FRED may revise historical data and may restrict redistribution of particular market or third-party series; check individual source pages and their licence terms, particularly before public redistribution.

## Customize the terminal

All definitions are in `config.json` (name, FRED or STOOQ series ID, display format, transform, frequency, impact class and alert threshold). To add a compatible source, copy an entry and change its fields. Existing classes can be reused in the chart and impact radar. `create_config.py` is the optional template generator, and **re-running it overwrites manual changes to `config.json`**. For a different API, add a corresponding branch in `update_series()` inside `refresh.py`.

The displayed latest observation always carries its **observation date**. The collector keeps last-good series if individual sources fail and lists failures on **Sources**. Scheduled snapshots begin only after the first live run; historical information collected from sources does *not* recreate prior dashboard vintages. Public feeds can change or rate-limit unexpectedly, particularly official APIs and some RSS outlets; this is not a guaranteed SLA product.

## Security, privacy and financial risk

This project does not require a brokerage login, order permissions or financial account credentials. Browser state is local; daily data files are stored in the GitHub repository. On a public repo and public Pages site, histories and dashboard are **public**. Do not commit secrets. Telegram credentials belong only in GitHub Actions repository secrets.

Research tool only. No automated trading; no assurance on price timeliness, accuracy or forecasting ability. Verify important observations against the original release before transacting.

## Test the collector's calculations

```bash
python -m unittest discover -s tests -v
```

## Policy speaker and economic trend notes

The Fed Speak module archives official speeches from the Federal Reserve Board and New York Fed president, with curated sourced policy remarks and conservative provisional phrase-matches for newly detected speech text. It is **not** a complete, real-time 12-Reserve-Bank coverage solution. Each statement is dated, and older guidance may not describe a speaker's current view. The tracker does not assert a committee rate decision from speaker counts. **CME FedWatch probabilities must be checked separately** until licensed or official data access is integrated.

The **Releases** tab shows the underlying last 12 *calendar months* of observations where available, with prior-period change, window range and history tape. Quarterly GDP shows around four reference periods; monthly series about twelve; weekly around 52. It is **not a historical calendar of published economic surprise versus consensus**, which requires a separate release-vintage dataset and consensus provider.
