# W21 Early Crossover
Private investment research. No orders, no public data distribution.
## Strategy
Weekly SMA5 crossing or approaching SMA20/SMA21 from below after a decline. Prefer sectors with strong relative returns and turnover over the last 2–3 weeks; do not automatically exclude older leaders. Compare pre-cross and confirmed signals, sector duration and renewed strength.
References: Murphy, Weinstein, Minervini; Brock et al. (1992), Sullivan et al. (1999), Moskowitz & Grinblatt (1999), Lee & Swaminathan (2000). Combined strategy is an unvalidated hypothesis.
## Validation
Per research/VALIDATION_PROTOCOL.md: collection warmup from 2021-06-01; development 2021-12-01–2023-12-31, validation 2024, holdout 2025-01-01–2026-11-30. The holdout has already been inspected in exploratory studies and is not untouched evidence. Point-in-time sectors, adjusted OHLC, delistings, transaction costs, next-session execution. No recommendations until verified. Raw KRX prices are not adjusted research data.
## Deployment
Private repository is not equivalent to private website. Keep workers.dev and preview URLs disabled until Cloudflare Access and origin authentication are verified. Store KRX_API_KEY only as a server secret; rotate previously exposed keys. No public R2 buckets.
Initial scaffold only; actual data and backtest not yet verified.
