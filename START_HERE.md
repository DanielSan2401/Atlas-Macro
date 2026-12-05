# ATLAS 2.1 — quick start (no coding required)

## What's new

- **Live Wire** — FinancialJuice's public X timeline, embedded in the dashboard. ATLAS asks X for a refreshed timeline every **5 minutes while Live Wire is open**. X controls actual post delivery and may require sign-in or block embedding. Also includes direct links to FinancialJuice news, official widget options and its licensed API. Not a guaranteed real-time tradable feed.
- **Fed Speak** — Official source-linked speech excerpts and cautiously described hawkish/dovish indications, with a reference to the next rate-setting meeting and a direct CME FedWatch link. Conditional and possibly stale: not a prediction of any FOMC vote.
- **Releases** — 12 calendar months of official economic observations, charts, previous-period differences and CSV archive. Source observation period is not the release publication timestamp.

## Get a daily-updated ATLAS website

1. Download `ATLAS_Macro_Terminal_v2_Deployable.zip` from the ChatGPT answer and extract it to an ordinary folder on your Windows PC, e.g. `Documents/atlas-macro`.
2. Install **GitHub Desktop**: https://desktop.github.com/ and sign in to your GitHub account (`DanielSan2401`).
3. In GitHub Desktop, choose **File → Add local repository → Choose** and select your extracted folder. If prompted that it's not a repository, choose **Create a Repository Here** (keep name `atlas-macro`).
4. Commit all files, including the hidden `.github/workflows` directory. Use summary `Install ATLAS`. Click **Commit to main**, then **Publish repository**. To use free public GitHub Pages, make the repository **Public** (do not place personal secrets in it).
5. Open your repository on GitHub.com, then **Settings → Pages**. Under **Build and deployment**, choose **Source: GitHub Actions**.
6. Open **Actions** and run the workflow named **ATLAS macro data refresh** using **Run workflow** (choose the `main` branch if asked). If disabled, enable GitHub Actions first.
7. When the workflow completes, open **Settings → Pages** and click **Visit site**. Your URL will normally be `https://danielsan2401.github.io/atlas-macro/`. The site displays its last successful public data refresh. Bookmark it.
8. The data collector now runs at **06:17, 13:17 and 20:17 UTC**, approximately (GitHub Actions scheduling can be late). Your *Live Wire* tab uses X's embed separately while the page is open — it does not wait for the macro collector.
9. Optional: set up a free FRED API key and Telegram bot secrets as explained in `README.md`. Neither is required for basic display.

## Practical limitations

- The ZIP opens in demo mode with **synthetic example values**. It switches to genuine observations only after the first successful data collection workflow.
- **Live Wire** uses an embedded external X account; it may fail in a downloaded local HTML file or privacy-blocking browser, and isn't equivalent to an authorised FinancialJuice API or licensed news squawk. Reload it, open X directly, or use FinancialJuice directly if blocked.
- Economic macro observations may only update monthly or quarterly. GitHub Actions may refresh 3 times per day but cannot accelerate official releases.
- No broker integration or automated trades. Data and impact interpretations are research signals, not financial advice or execution instructions.

For technical details and troubleshooting see `README.md`.
