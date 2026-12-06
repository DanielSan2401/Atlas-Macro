# ATLAS — Real-time futures quotes: setup and licensing

## Why TradingView's futures widget is unavailable

TradingView's own widget documentation says: "This symbol is only available on TradingView" means the instrument cannot be displayed in third-party website widgets, in **any** timeframe. A paid TradingView market data entitlement is attached to the TradingView account; it does **not** unlock website embeds or a downloadable raw quote API.

- TradingView official widget FAQ: https://www.tradingview.com/widget-docs/faq/data/
- TradingView subscriptions: https://www.tradingview.com/pricing/
- TradingView terms: https://www.tradingview.com/policies/

Do not scrape TradingView's private data endpoints, proxy an authenticated session into ATLAS, or attempt to scrape/republish quotes through a public website.

## Current ATLAS state

- ATLAS runs as a **public GitHub Pages** site. Its scheduled collector runs **three times a day**, not continuously.
- The FRED `SP500` feed is a **cash-index close**, not CME `ES` futures. NQ and Nasdaq Composite are also different contracts/indices.
- The Futures Charts page provides links to open the corresponding instrument **in your own logged-in TradingView tab**. Its live futures price tiles are marked **NOT CONNECTED** until a licensed source exists. No unsupported TradingView futures iframe is loaded.

## Practical ways to get exchange-authorised, live contract prices

### A. Broker API (check existing entitlement first)

Ask the broker that handles your CME futures trading whether an API is enabled for **personal display** of CME, CBOT, NYMEX and COMEX quotes; whether an additional API-specific market-data subscription is required; and whether a private third-party dashboard may use the data. For example IBKR's TWS API has streaming market data, but it needs appropriate live market-data subscriptions and API permission; not every broker allows third-party streaming automatically.

- IBKR live data API: https://ibkrcampus.com/docs/tws-api/doc/introduction
- IBKR market data: https://interactivebrokers.github.io/tws-api/market_data
- Tradovate API can have separate CME subvendor licensing requirements: https://support.tradovate.com/s/article/Tradovate-API-Access?language=en_US

### B. Licensed streaming data provider (independent)

A provider such as Databento can supply exact CME Globex contracts with trades and best bid/ask via a documented real-time API. Establish your **personal** licensing and exchange permissions, monthly costs, device limits, and whether website display or non-display processing is permitted.

- https://databento.com/futures
- https://databento.com/docs/api-live
- https://www.databento.tech/docs/portal/live-data

Real-time CME/CBOT/COMEX/NYMEX products are not supplied by the existing free FRED/STOOQ collector. ICE US Dollar Index (DX) is a separate venue/licence.

## Required private architecture

```text
CME authorised broker or data vendor
     -> private authenticated streaming collector (WebSocket/TCP, not GitHub cron)
     -> validate instrument + exact expiry + price type + bid/ask + tick size + source timestamp
     -> last-good quotes cache + historical database (only if licence permits)
     -> authenticated HTTPS/WebSocket session
     -> ATLAS private frontend (never expose vendor credentials)
```

Avoid publishing raw licensed quotes and broker/API keys to the public GitHub Pages repo, public `data/embedded.js`, or GitHub Pages JavaScript. Use a **private authenticated dashboard** or run a collector locally on your own computer and access it through localhost. GitHub can remain the source-code repository.

### Mandatory quote correctness gates

1. **Exact contract**: display venue, instrument, exchange instrument ID and expiration (e.g. front-month vs `ES1!` continuous synthetic chart).
2. **Price type**: show last trade vs bid/ask vs prior settlement separately, never cross-label them.
3. **Timestamp**: exchange event time and receive time in UTC, plus an age counter.
4. **Staleness**: after an appropriately configured maximum age or feed disconnect, mark STALE/UNAVAILABLE rather than implying it is currently tradable; exchange closures are treated separately.
5. **Sequence and plausibility**: enforce tick increments, non-negative prices when applicable, bid<=ask for same order-book snapshot, exchange trading session and applicable daily limits; reject malformed packets.
6. **Independent reconciliation**: periodically compare selected quotes with an *authorised*, independent source for the same expiration, venue, price type and time. Record mismatches and quarantine egregious values.
7. **Audit trail**: record data provenance, collector errors, reconnects, adjustments, and an append-only timestamped history where the licence permits archiving.
8. **No blind trading alerts**: new signals require both a fresh quote and a valid macro release reference date. Alert logic is conditional analysis, not an instruction to trade.

### TradingView alerts are not a substitute

TradingView webhooks can deliver **discrete alerts** to a secure HTTPS endpoint when a configured alert fires, but they are not a continuous market-data API. Respect TradingView terms and CME redistribution/non-display licence requirements. They cannot promise a complete, lossless price stream.

- https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/

## User setup checklist

1. Choose broker API (existing broker if permitted) or separate licensed streaming data vendor.
2. Confirm authorised *personal display* and archive/non-display rights for all venues/products.
3. Obtain the vendor API credentials privately, **not in chat or GitHub source code**.
4. Provision a private streaming backend (server or local computer) and persistent storage.
5. Implement websocket connection, quote normalisation, contract rollover policy and audit guards.
6. Serve only authenticated streaming quote data to a private ATLAS instance.
7. Compare the same expiry and price type side-by-side with your logged-in TradingView chart during open trading hours.
8. Keep free public macro series and their historical series on their separate, scheduled collector.

**ATLAS is not yet connected to a live CME market-data API.** Only the exchange/broker/provider can grant this permission. Until it is connected, keep futures live pricing explicitly marked UNAVAILABLE.
