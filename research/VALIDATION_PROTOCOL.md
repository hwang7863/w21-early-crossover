# W21 research governance and independent validation

Status: proposed protocol, not evidence of completed independent reviews.
No strategy is production-approved until all gates pass.

## Roles
A: literature reviewer — primary sources, exact page/section, applicability and counterevidence.
B: quantitative researcher — independently specify calculations, data provenance, reproducible experiments.
C: skeptical reviewer — independently reproduce metrics from raw inputs, inspect bias, failed cases and costs.
Lead: reconcile disagreements and submit evidence-based proposal. If independent agents are unavailable, label reviews as single-reviewer simulations; do not claim independence.

## Required gates
1. Register hypotheses, formulas, parameters, universe, holding periods and comparison groups before looking at holdout results. User's weekly SMA5/20 or 21 and recent 2–3 week sector attention are hypotheses, not established findings.
2. Data audit: point-in-time universe and sector membership, delistings, corporate actions, trading calendar, missing/duplicate records, adjusted OHLC, raw-to-derived reconciliation. Distinguish industry proxies from news-driven themes.
3. Independently calculate indicators and trade outcomes on common fixtures and randomly selected dates; reconcile disagreements, including partial weeks, crossover boundaries, ties, holidays and missing prices.
4. Compare baseline crossover, early crossover, bottom reversal, sector filters, sector age/re-entry and turnover separately before combining. Include market benchmark and matched controls. No automatic exclusion of older leading sectors.
5. Execute at next tradable session, model costs, gaps, suspensions, liquidity and overlapping positions; distinguish maximum favorable excursion from realizable return. Report portfolio MDD, CAGR, win rate, expectancy, payoff ratio, sample size and uncertainty.
6. Five-year fixed research window 2021-12-01 through 2026-11-30; collection warmup starts 2021-06-01 (at least 26 calendar weeks before research). Development 2021-12-01 through 2023-12-31; validation calendar year 2024; locked holdout 2025-01-01 through 2026-11-30. Daily collection continues after the fixed research window. Existing data is retained. Record the scope change before performance analysis. Freeze conditions before holdout; use walk-forward and sensitivity checks, multiple-testing adjustment, clustered/block uncertainty estimates and regime comparisons. If holdout is reused, disclose it and obtain new prospective evidence.
7. Independent replication and disagreement log. A failed gate blocks production recommendations; absence of data is not a negative result. Do not manufacture metrics.
8. Final proposal: exact formulas, evidence citations, data coverage, experiment ID/code version, comparative results, uncertainty, counterarguments, accepted/rejected conditions, limitations, decision and prospective monitoring. Preserve failed experiments and reviewer signoffs.

## Current status
Actual KRX sample ingestion observed; full historical collection, adjustment, point-in-time sector data, independent replication, and live backtest are not verified. All signals are research-only.

## Scope change log
2026-12-10 — Collection extended backward to 2019-01-02 (collector END, payload cap 340 MB, D1 allocation guard unchanged at 400 MB). Reason: the full-philosophy subgroup (early sector revival + emerging laggard) has only ~21 signals in 2021-12..2026-11, too few to evaluate. Recorded before any analysis of 2019-2021 data. The fixed windows above stay as they are until the backfill is complete and checked; any new development window (e.g. 2019-07..2023-12) must be registered here before results are inspected. 2025-2026 remains an already-exposed holdout.
2026-12-11 — Owner-requested variant: within-sector leaders instead of laggards, a turnover-backed rebound in the 4 weeks before the cross, and recent attention (top-30 daily turnover in its market within 20 sessions; proxy for real-time search ranking, which has no free history) instead of the sector-revival flag. Requested after seeing one live outcome (RFHIC, cross week 2026-11-27), so 2021-12..2026-11 results for it are exploratory and in-sample; the original laggard/revival definition and results are retained. Confirmation must come from 2019-01..2021-11 (not yet inspected for any variant) and from new signals after 2026-12-11.
2026-12-11 — Owner-described signal added for separate comparison: the 5-week average breaking up through the 10-, 20- and 60-week averages after a bottom (exploratory_ma_stack). The frozen 20/21-week cross is unchanged. 60-week averages first exist in 2022-08 with the current data; confirmation again requires 2019-2021 data and new signals.
2026-12-11 — Owner entry rule added for separate comparison (exploratory_breakout): buy the breakout from a flat 12-session bottom box on a >=3x turnover surge at box high x 1.10, before the weekly cross. Box length and limit were fitted to two owner examples (한국피아이엠 49,350, 하이젠알앤엠 ~18,000 in 2026-11), so 2021-12..2026-11 results are in-sample; an intraday variant uses the trigger day's full turnover (mild look-ahead) and a confirmed variant enters from the next session.

### 2026-12-11 — forward (prospective) signal log
From 2026-12-11 the rules w21_cross20/21, stack_x10_shape (flat base + narrowing + 5w over 10w + sector leader + volume
rebound) and breakout_conf (12-session bottom box, 3x turnover, close above box, entry at box high x1.10) are frozen as
written in research/forward_log.py. Each new signal is logged when it first appears, before any outcome exists; outcomes
are added later and entries are never edited otherwise. This is the only genuinely out-of-sample evidence; no
conclusion before at least 30 closed entries per rule.

### 2026-12-11 — breakout combined with the owner's weekly picture
Owner clarified the two stocks were examples of the entry moment. Added breakout cohorts that also require the weekly
picture at the last completed week before the breakout (flat 5w bottom, narrowing 5w/20w gap, 5w within 3% of the 10w
line), with leader / volume-rebound / attention variants. Shape thresholds reuse the MA-stack study; nothing tuned to
results. Past periods are already exposed; this is exploratory only.

### 2026-12-11 — breakout: lower entry limits, 5% weekly stop, sequential one-position simulation
To test "lose less": entry limits at box high x1.05 and x1.03 (confirmed mode), a weekly-close -5% stop, and a
sequential all-capital one-position simulation per calendar year (owner asked for a compounded 1-year figure from 20M KRW).
Many variants are compared on exposed data; any best variant is optimistic and needs unseen 2019-2020 and forward data.

### 2026-12-11 — robustness check on the 5 available years (owner accepts lower accuracy)
Rule frozen before the run: intraday breakout + weekly picture + top-30 turnover within 20 sessions, +20% / weekly -10% / 30 sessions.
Checked on neighbouring settings (box 10/12/15, surge 2.5/3/4x, limit 1.05/1.10/1.15), per calendar year, with month-resampled
95% intervals, and against the unfiltered breakouts. Pass criteria written before results: most neighbours (>= 2/3) positive and
above breakout-only, the base interval of the mean not mostly below zero, and no single year carrying the whole result.

### 2026-12-12 — faster earnings source (fnlttMultiAcnt)
Receipt-level XBRL collection runs at ~200 receipts per 10 minutes and scheduled runs fire irregularly; 47k receipts would
take months. Added research/dart_multi.py: OpenDART major accounts for 100 companies per request. Each value is usable only
from the weekday after its own rcept_no date (a corrected filing therefore counts from the correction date). Gaps: current
companies only (delisted missing), standard account names only, three-month vs cumulative interpretation checked in summary.
The earnings study can use it with source=multi; results are labelled separately from the XBRL source.
Forward log: breakout entries now also record the weekly picture flag before any entry (definitions unchanged).

### 2026-12-12 — owner correction: the flat 5w line must be at the bottom
Owner looked at 비나텍 (flagged by stack_x10_shape) and said it is not the weekly picture: it was a plateau after an
October rise, not a bottom. New flag bottom_shape = weekly picture AND the 5w line below the 20w line in every one of the
8 weeks before the signal week. Added as separate breakout cohorts and as an extra forward-log attribute; earlier flags kept.

### 2026-12-13 — owner's two weekly patterns, with earnings
Owner: 비나텍 is a good candidate (a leader that ran, rested above the 20w line and re-breaks; business is good; the whole
curve slopes up), while 애니플러스 is weaker (the whole curve slopes down, it just popped up). Added
research/exploratory_pullback.py comparing uptrend_rebreak and bottom_first (tagged by the 60w line's 8-week slope), each
with the major-account earnings filter (dart_multi, 97.9% three-month/cumulative agreement, unverified). Definitions written
before results; data from 2021-06 so signals start about 2022-08.

### 2026-12-13 — PRE-REGISTERED: proving the edge is not luck (written before any result of this test)
Owner's goal: never lose the market's flow; combine the owner's hypotheses to find the best entry; show with numbers that
the probability of profit exceeds the probability of loss and that results like "20M -> 200M" are not chance.
Method (research/exploratory_proof.py):
1. Rule menu, fixed now: pattern {uptrend_rebreak, bottom_first} x up to 3 filters from {leader, recent top-30 attention,
   earnings improving, market up (equal-weight index above its 100-day mean), volume rebound} x stop {weekly -7%, -10%};
   +20% target, 30 sessions, cost 0.5%, entry next session open.
2. Walk-forward: for each test year Y in 2024, 2025, 2026 the rule is chosen ONLY from signals before Y (highest mean net
   return with at least 30 past signals); its signals in year Y are the out-of-sample record. Nothing from Y is used to choose.
3. Random-stock baseline: every out-of-sample trade is replaced by a random stock of the same market bought at the same
   open with the same exits, 2,000 times; also the one-position compounded path.
Success = ALL of: (a) out-of-sample mean net > 0 overall and in at least 2 of 3 years; (b) profitable trades > 50% of
out-of-sample trades; (c) out-of-sample mean beats at least 95% of random draws (p < 0.05); (d) the compounded path beats
at least 95% of random paths. Anything less is reported as "not proven". A final check on unseen 2019-2020 follows once
those prices are complete; it cannot change the rule.

### 2026-12-13 — owner-requested exit comparison: half at +20%, trail the rest
Owner asked to test selling half at +20% and trailing the other half (after the path study showed 61-65% of trades that
reach +20% go on to +30%). Variants trail 10% / 15% from the highest high, inside the 30-session limit, plus a 60-session
remainder variant (breaks the limit, comparison only) and a full-trail variant. The existing "sell all at +20%" rule is kept
and compared on the same trades; the owner decides any change to the exit philosophy.
Result (2026-12-13, owner's verdict "failure"): per-trade means barely change (whole set -0.2% vs -0.1%; profitable share
identical 40-44% because pre-target stops are the same); the remainder is often trailed out near +10% by mid-run swings.
Not adopted. The existing "sell all at +20%" exit stays; split variants are not added to the forward log. Results kept in
research/status/exploratory_split_adjusted.json.

### 2026-12-13 — PRE-REGISTERED: unseen-period test (written before any 2019-2021 signal is looked at)
D1 prices reached 2019-09-16 (backfill continuing toward 2019-01). No study has produced a signal before 2022-08; prices
before 2021-06 have never been read by any study. Once prices reach 2019-01-02 the test runs ONCE:
- Window: signals from the first week the 60-week line exists (about 2020-03) to 2022-07-31; earlier data only warms up lines.
- Frozen rules, no re-tuning: (1) the rule the walk-forward chose last (uptrend_rebreak + attention + earnings improving +
  market up, weekly -10%); (2) the owner cohort uptrend_rebreak + leader + attention (weekly -7%); (3) uptrend_rebreak alone.
  Exit unchanged: +20% sell all, 30 sessions, cost 0.5%, next-session open entry; earnings point-in-time from dart_multi.
- Success for each rule = mean net > 0, profitable trades > 50%, and mean beats 95% of 2,000 random same-market draws.
  Also reported: count, hit rate, compounded path vs random. Fewer than 20 trades = "too few to judge", not a pass.
- 2020 contains the COVID crash and rebound; results are reported by year as well, and nothing is excluded.

### 2026-12-13 — OWNER DECISION: success criterion option 1 (recorded before any unseen-period result)
Owner chose option 1: keep the +20% sell-all exit; success = mean net > 0 AND mean beats 95% of random same-market draws
(compounded path vs random also reported). "Profitable trades > 50%" is no longer a pass condition, because a +20% target
with a weekly stop wins less than half the time by design (40-45% so far). It is still reported for every rule.
This changes the pass rule of the unseen-period test above; it was decided before any 2020-2022 signal was looked at.
Earlier verdicts stay as written (the 2024-2026 walk-forward also failed c and d, so it remains "not proven").

### 2026-12-13 — owner's question: at about +15%, was there a signal to keep holding?
research/exploratory_halfway.py, uptrend_rebreak trades (and leader + attention). Moment = first close at +15% or more
while no high has reached +20%. Signals fixed before results, all known at that close: reached +15% within 5 sessions,
that day's turnover at least 2x its 20-session average, close within 3% of the day's high, day gain at least 8%; plus the
entry attributes leader / attention / earnings improving / market up. Outcome: reach +20% within the 30-session window,
fall back to entry +5% first, and "sell now" vs "hold to +20% or window end". Exploratory; does not change the exit rule.

### 2026-12-13 — owner's question: sell the held stock to switch to a new signal?
research/exploratory_switch.py. While one uptrend_rebreak trade is held (up to 30 sessions), new same-cohort signals appear.
Rules fixed before results: never (existing), always, losing (held trade below entry at the new signal's open), stagnant
(below +5% after 10+ sessions), losing_or_stagnant, to_better_earnings (new one earnings improving, held one not). Switching
sells at the new signal's entry open (cost 0.5%). Reported as overlapping pairs by held-trade state and as one-position
compounding. Cohorts: all, earnings improving, leader + attention, leader + attention + earnings; stops w7 and w10.
Exploratory; the owner decides any switching rule.

### 2026-12-14 — forward log gains the owner's main pattern; holdings check
- forward_log adds rule uptrend_rebreak (exactly exploratory_pullback.patterns; leader / attention / volume rebound /
  point-in-time earnings recorded at the signal). Definition frozen 2026-12-14; signals from the week ending 2026-12-11.
  Price window widened from 70 to 80 weeks so the 60-week line exists; other rules unchanged.
- research/holdings_check.py: the owner's real purchases (research/holdings.json, no amounts) are checked nightly against
  the unchanged exit (+20% / 30 sessions / weekly stop). Default answer is hold; "switch review" only when the holding is
  stagnant (10+ sessions, below +5%) and a new signal is a leader with improving earnings — from the switch study, not
  proven. Each check is recorded so advice can later be scored against what happened.

### 2026-12-14 — unseen-period test: implementation notes (written before running it)
research/unseen_test.py runs the 2026-12-13 registration once. Two points the registration left open, fixed now before any
result: (1) rule 3 names no stop, so weekly -10% (the pullback study's default) is the judged one and -7% is shown beside it;
(2) corporate-action factors for 2019-2022 are derived inside the window by the existing KRX base-price method, because the
stored factors start in 2021-06. Prices loaded 2019-01-02..2022-10-31 so 30-session exits after 2022-07-31 can finish.
The equal-weight index of all stocks (our own proxy, not the official index) is shown as a reference only.

### 2026-12-14 — RESULT: unseen-period test (run once, as registered)
Prices 2019-01-02..2022-10-31 complete (945 sessions, no unpaired dates); 1,370 corporate-action factors derived in-window.
Signals 2020-04-24..2022-07-29; 1,689 uptrend_rebreak signals. Random baseline 2,000 draws each.
- R1 attention + earnings + market up, w10: 145 trades, mean +1.2%, profitable 42%; random mean +2.3%, p 0.85; one-position
  path x0.71 vs random median x1.16. FAIL. (2020 +7.0%, 2021 -2.4%, 2022 -6.5%)
- R2 leader + attention, w7: 131 trades, mean -0.4%, profitable 37%; random +2.0%, p 0.99; path x0.39 vs x1.27. FAIL.
- R3 uptrend_rebreak alone, w10: 1,684 trades, mean +2.9%, profitable 51%; random +2.2%, p 0.012 -> PASS on the
  registered per-trade rule; but one-position path x0.87 vs random median x1.34 (p 0.77). w7: mean +2.7%, p 0.014, pass.
- Reference: equal-weight index of all stocks 2020-04-27..2022-07-29: KOSDAQ +54%, KOSPI +64% (our proxy).
Reading: the filters chosen on 2022-2026 data (leader, attention) did not carry over and were worse than random stocks;
the owner's base pattern beat random stocks per trade in both periods, but one-position compounding lost and lagged the
market. No rule changes follow from this; the forward log keeps recording all rules.

### 2026-12-14 — PRE-REGISTERED: market-direction rules (owner request; written before any result)
Owner asked whether checking the market's direction first (O'Neil) helps. research/exploratory_market.py.
Index: our equal-weight index per market (KOSPI / KOSDAQ; daily returns clipped +-30%, >= 100 stocks), "volume" = the
market's total turnover. A stock's signal uses its own market's state at the close BEFORE its entry session.
Rules, fixed now:
  M1 index above its 50-session mean
  M2 index above its 200-session mean
  M3 index above its 50-session mean AND that mean higher than 10 sessions earlier
  M4 at most 4 distribution days (index down >= 0.2% on higher turnover than the day before) in the last 25 sessions
  M5 O'Neil state: starts "down"; a rally day count starts at the lowest close since the state turned down (a new low
     restarts it); a follow-through day (count >= 4, index +1.5% or more, turnover above the day before) turns it "up";
     "up" ends when 5+ distribution days fall in the last 25 sessions or the index closes below the rally's low.
Trades: uptrend_rebreak, +20% / 30 sessions / weekly -10% (judged) and -7% (shown), 0.5% cost. Signals 2020-04..2022-07
from the unseen-test window (prices 2019-01..2022-10, in-window factors) and 2022-08..2026-11 from the standard window.
A rule "works" only if ALL hold: (a) mean of trades taken when the rule says buy > mean of trades it skips, overall and in
at least 5 of the 7 years 2020-2026 (years where either side has fewer than 10 trades do not count for or against, and at
least 4 years must count); (b) the one-position compounded path using only allowed trades ends above the path without
the rule; (c) (a)'s overall comparison holds in BOTH windows separately. Reported for every rule, pass or fail. Five rules
are tested at once, so one pass could be luck; that is stated with the result. Unseen data is used up; this is in-sample.
Clarification written before running: "5 of 7 years" with some years not counting is read as the same proportion of the
counted years (better in at least 5/7 of them, at least 4 years counted).

### 2026-12-14 — RESULT: market-direction rules (pre-registered, in-sample)
3,401 uptrend_rebreak trades 2020-04..2026-11 (w10). None of M1-M5 met all three conditions -> NOT shown to work.
- Closest: M3 (index above its 50-session mean and that mean rising): taken +2.0% vs skipped +0.1% per trade; one-position
  path x5.65 vs x2.65 without it; better in both windows; but better in only 4 of 7 years (2020, 2022, 2026 worse) -> fail (a).
- M2: path x3.38, both windows, but only 2 of 7 years. M1, M4: fail. M5 (O'Neil state): better in 5/7 years (w10) but path
  x0.15 and worse in 2020-2022 -> fail.
- Reference (not a pass condition): on the equal-weight index itself, holding only on M5 "up" days gave KOSDAQ x1.05 vs
  x0.70 and KOSPI x1.38 vs x0.95 over 2022-08..2026-11, and slightly better in 2020-2022.
No rule change. Owner decides whether to keep a market filter as a separately logged attribute.

### 2026-12-14 — market caution recorded (owner agreed), no rule change
The forward log now stores, for each new pending entry, the market state at its signal (market_m3, market_m5 from
exploratory_market) and the current state per market (market_now); the holdings check shows it. It is a caution only:
the market-direction test did not pass, so no entry or exit rule uses it. Forward results will show whether it helps.

### 2026-12-14 — owner's market view recorded (research/owner_views.json)
"Further decline, then sideways", stated 2026-12-14 with data through 2026-12-11, while the system showed yellow (M5 up,
M3 not). Scored on 2027-01-14 and 2027-03-15 against our equal-weight index; scoring rule written in the file now.

### 2026-12-14 — PRE-REGISTERED: one-time entry vs pyramiding vs averaging down (owner question; written before results)
research/exploratory_scaling.py, uptrend_rebreak signals 2020-04..2026-11 (same two windows as the market test).
Exit rule unchanged and measured from the first entry price: +20% target, 30 sessions, weekly stop (-10% judged, -7%
shown); the whole position leaves together. Variants:
  full     all capital at the next-session open (existing rule)
  pyramid  half at the open; the other half when price first reaches +5% (fill at +5%, or the open if it gaps above)
  average  half at the open; the other half when price first falls to -5% (fill at -5%, or the open if it gaps below)
The add can happen from the entry session up to the session before the exit; if it never triggers, that half stays in cash
(0%). Cost 0.5% round trip on each half. Reported: per-trade mean on total capital, profitable share, worst, by year, and
the one-position compounded path. "Better" = higher mean AND higher compounded path AND better in both windows.
Result (2026-12-14): neither variant is better. w10, 3,401 trades: per-trade mean full +1.39%, pyramid +0.99%, average
+1.00%; chained one-position path full x2.65, pyramid x1.23, average x2.32. Pyramid worse in both windows. Averaging down
(bounded by the unchanged stop) raised the profitable share (44->47%, 51->54%) and lowered the worst drawdown, but lowered
the mean in 2020-2022. w7: full x0.80, pyramid x0.48, average x1.00. The existing one-time entry stays.

### 2026-12-15 — PRE-REGISTERED: splitting money across several signals (written before any result)
research/exploratory_portfolio_split.py. uptrend_rebreak signals, both windows (2020-04..2022-07 and 2022-08..2026-11),
exit unchanged (+20% / 30 sessions / weekly -10% judged, -7% shown), cost 0.5%.
Portfolio with N slots (N = 1, 5, 10): on each entry day, signals are taken in order of larger turnover surge while slots
are free; each new position gets (current portfolio value / N) at the open; unused money stays in cash at 0%. Value is
marked daily at closes. Reported per window: final multiple, max drawdown (daily), yearly returns, and the share of start
days whose value one year later is higher (one-year success rate) with its worst 5%.
Baseline: the same portfolio rules on random stocks of the same market entered on the same days with the same exits,
200 repetitions; reference: equal-weight index held.
Success for N = 10 (and separately N = 5) = in BOTH windows: (a) final multiple above 95% of the random portfolios,
(b) one-year success rate above the random portfolios' median and above 60%. Anything less is "not proven".
Result (2026-12-15): NOT proven for N=5 or N=10 (both stops). 2022-08..2026-11 (w10): N10 x1.93, max drawdown 24%,
one-year success 75%, random portfolios median x0.98 (p 0.010) -> passes there; N5 x1.58 (p 0.060). 2020-04..2022-07 (w10):
N10 x1.38, one-year success 47%, random portfolios median x1.50 and success 68% -> fails (worse than random in a rising
market). Splitting lowered max drawdown in both windows (N1 55-59% -> N10 24-32%). Equal-weight index: 2020-22 KOSDAQ +52%,
KOSPI +62%; 2022-26 KOSDAQ -14%, KOSPI +20%. No rule change.

### 2026-12-15 — three-reviewer audit; owner drops the multi-position work
An audit (validation, practitioner, risk) found: timing clean; filter failures robust; the base-pattern edge may be
volatility/size (random pool included SPACs, preferreds, illiquid names) and its p-value is overstated by week
clustering; and a deviation from the 2026-12-15 registration: portfolio and sequential tie-breaks used absolute weekly
turnover (exploratory_pullback.py surge = weekly turnover), not a surge ratio, so N1/N5/N10 path results are confounded.
Owner decision (2026-12-15): drop the multi-position ("splitting") line of research; its results stay as recorded, with
this caveat.

### 2026-12-15 — PRE-REGISTERED: fair re-test of the base pattern (written before any result)
research/exploratory_fair.py. uptrend_rebreak signals in both windows (2020-04..2022-07, 2022-08..2026-11), existing exit
(+20% / 30 sessions / weekly -10% judged, -7% shown), cost 0.5%.
Universe for signals AND controls: common shares only (code ending in 0, name without 스팩), 20-session average turnover
before entry >= 3bn KRW. Controls, drawn per signal from the same market on the same entry day, 20 draws each:
  matched     same decile of 60-session daily-return volatility AND same decile of 20-session average turnover
              (deciles among that day's eligible stocks; if the cell is empty, same volatility decile only)
  trend_only  stocks meeting the trend part of the pattern at the same week (60w line up over 8 weeks, 20w above 60w,
              close above 60w) but without that week's signal
Per trade, difference = actual net - mean of its 20 control nets. Significance by bootstrapping signal WEEKS (2,000
resamples): p = share of resampled mean differences <= 0.
The base pattern "beats" a control if the mean difference > 0 with p < 0.05 in BOTH windows. Matched is the judged
control; trend_only is reported as a separate question (does the 5w/10w re-break timing add anything over the trend).
Also reported: how many signals the universe filter removed, and results by year.

### 2026-12-15 — forward log: extra attributes frozen now (recorded at signal time, used by no rule)
From the audit's practitioner review; recorded for every new pending entry so live results can test them later. Weekly
bars of the stock up to the signal week i (breakout signals: the last completed week before the signal day):
  rs_pct            percentile (0-100) within its market of 2 x (126-session return) + (252-session return) at the last
                    session on or before the signal date, among stocks with 253+ sessions
  extension         signal-week close / lowest low of weeks i-8..i-1 - 1
  rest_depth        (highest high - lowest low) / highest high over weeks i-8..i-1
  tight3            highest / lowest of the weekly closes of weeks i-2..i - 1
  dryup             mean turnover of weeks i-3..i-1 / mean turnover of weeks i-23..i-4
  rebreak_volume    turnover of week i / mean turnover of weeks i-10..i-1
  liquidity20       mean daily turnover of the 20 sessions up to the signal date (KRW)
  earnings_accel    consolidated (else separate) standalone-quarter operating profit, values available by the signal
                    date: YoY growth of the latest quarter > YoY growth of the quarter before (None if not computable)
None where history is too short. Not used for grading until 30+ closed entries exist.

### 2026-12-15 — result: fair re-test of the base pattern (uptrend_rebreak) — NOT PASSED
research/status/exploratory_fair_adjusted.json (run 2026-12-15 01:44 UTC). Universe: common shares, 20-session turnover
>= 3bn KRW (removed 672-739 signals per window). Mean net / difference vs control / week-block p:
  2022-08..2026-11  w10: mean -0.07%; matched +0.87%p p 0.064; trend_only -0.30%p p 0.73
                    w7 : mean -0.20%; matched +0.77%p p 0.071; trend_only -0.30%p p 0.73
  2020-04..2022-07  w10: mean +1.51%; matched +0.95%p p 0.031; trend_only +0.88%p p 0.058
                    w7 : mean +1.38%; matched +1.07%p p 0.019; trend_only +0.81%p p 0.054
Verdict: no policy/control passes in both windows. In liquid stocks the 2022-26 mean is about zero, and versus the same
trend without that week's re-break the signal adds nothing (2022-26) or is not significant (2020-22). The earlier R3 pass
is therefore not robust to a liquidity floor, matched volatility/turnover controls and week clustering. Best reading: the
re-break week itself is not shown to add an edge beyond being in an uptrend. Forward log continues unchanged.

### 2026-12-15 — diagnostic: owner's own entry point on 지씨지놈 (KOSDAQ:340450), research/case_check.py
Owner: the pattern he likes was around 2026-09-07; by the 2026-12-11 signal it had risen too far. Raw weekly data:
our price history for this code starts 2025-06-20, so the pattern (needs 68 weeks) could not be evaluated before
2026-10-02; it first fired in the week ending 2026-12-11 (close 10,580, extension 76%). Week ending 2026-09-04: close
5,510, extension 34%, weekly turnover 1.6bn KRW (below the 3bn/day liquidity floor). Lessons, not rules: (1) the
pattern cannot see stocks with short history; (2) the owner's preferred point already measured +34% above the 8-week
rest low, so a 30% "late" cut would have excluded it — no extension threshold is registered; the briefing shows the
number without a label; (3) that point was illiquid. One hindsight example; proves nothing.

### 2026-12-15 — owner correction: "late" means measured from the first rise and settle, not from an 8-week low
Owner: his criterion is literally "rose once, then settled back down" (the 2026-12-13 pattern: ran, rested, re-breaks).
The 8-week rest low used above mixes the pre-rise base into the rest. Forward log adds, frozen now, for pending entries
(weekly bars up to the signal week i):
  pop           highest high from the base week to i-1 / base - 1, base = lowest weekly low of weeks i-25..i
  pullback      1 - lowest low from the peak week to i-1 / peak
  above_settle  close of week i / that settle low - 1
  from_base     close of week i / base - 1
지씨지놈 with these (raw weekly): 2026-09-04 (owner's point) pop +48%, pullback 15%, above_settle +8%, from_base +34%;
2026-12-11 (rule signal) pop +192%, pullback 18%, above_settle +8%, from_base +158%. The distance from the settle low is
the same; what separates the owner's point is the size of the rise before it (first rise vs a second, much larger one).
No threshold is registered; the 30% "late" remark above is withdrawn. Tested only after 30+ closed entries.

### 2026-12-15 — PRE-REGISTERED: the owner's "rose once, then settled" (written before any result of these tests)
research/exploratory_first_rise.py, both windows (2020-04..2022-07 and 2022-08..2026-11), adjusted prices, the fair
re-test universe (common shares, 20-session turnover >= 3bn), its matched controls (20 draws, same volatility and
turnover deciles) and week-block bootstrap. Exit +20% / 30 sessions; weekly -10% primary, -7% reported.
Test 1 — uptrend_rebreak split into thirds by pop (rise before the signal, signal_fields.pop_settle), cut points from the
liquid common-share signals of each window. PASS in a policy if in BOTH windows the lowest third has mean net > 0,
beats its matched controls (block p < 0.05) and has a higher mean than the highest third.
Test 2 — first_rise_settle (26 weeks of history only): 5w crosses above 10w at week i; base = lowest low of weeks
i-25..i-3; peak after it up to i-1 with 30% <= pop <= 100%; >= 2 weeks since the peak; settle low >= 10% below the peak
and keeping at least half of the rise; 8-week cooldown. PASS if in BOTH windows mean net > 0 and it beats matched
controls (block p < 0.05). The 30-100% limits come from one owner example (지씨지놈, pop 48% in 2026-09) and are fixed now.
Caveat: both windows were inspected before, so a pass means "promising", confirmed only by the forward log.

### 2026-12-15 — result: owner's "rose once, then settled" — NEITHER TEST PASSED
research/status/exploratory_first_rise_adjusted.json. Pop thirds of uptrend_rebreak (cuts ~74% and ~130% in both windows).
Mean net / difference vs matched controls (block p), weekly -10%:
                     2022-08..2026-11              2020-04..2022-07
  low  (<74%)        +0.7% / -0.0%p (0.50)         +2.1% / +1.3%p (0.04)
  mid  (74-130%)     +0.5% / +2.3%p (0.01)         +2.3% / +1.9%p (0.007)
  high (>=130%)      -1.4% / +0.3%p (0.36)         +0.1% / -0.4%p (0.66)
  first_rise_settle  -0.6% / -1.3%p (0.87), n 220  +3.2% / +0.5%p (0.25), n 352
Test 1 fails (low third does not beat controls in 2022-26); test 2 fails in both windows. first_rise_settle did not fire
on 지씨지놈 in 2026-09: the 5w line likely never fell below the 10w line during that rest, so the cross trigger misses the
owner's point (a translation error in the trigger, recorded, not re-tuned).
Observed, NOT pre-registered (hypothesis for the forward log only): the highest-rise third was the worst group in both
windows, and the middle third beat its controls in both (w7 p 0.004 / 0.002). Pop is already a forward-log field.

### 2026-12-15 — PRE-REGISTERED: data-led discovery, then one holdout test (written before any result)
Owner asked to find the pattern again. To avoid fitting numbers by eye, research/exploratory_discovery.py lets the data
choose and tests the choice once. Sample: every liquid common share (20-session turnover >= 3bn KRW) in every week with
64+ weeks of history; entry next session's open; exit +20% / weekly-close -10% / 30 sessions; cost 0.5%.
Excess = net minus the mean net of all samples entering the same day (removes the market's move).
14 point-in-time weekly features: pop, pullback, above_settle, from_base, weeks_since_peak, rest_depth, tight3, dryup,
rebreak_volume, 26-week return, close vs 20w and 60w lines, 4-week slope of the 20w line, 60-session daily volatility.
Discovery window: signal weeks 2020-04..2022-07 only (in-window corporate-action adjustment). Quintile cuts from that
window; candidates = every single-feature range and every two-feature combination of contiguous quintile ranges with
n >= 300; ranked by the t-value of mean excess; the top 3 (distinct feature sets) are frozen with their cut values.
Holdout: 2022-08..2026-11, used once. A rule PASSES if mean net > 0 and mean excess > 0 with week-block bootstrap
p < 0.05/3. Caveat: 2022-26 was inspected in earlier studies of other rules, though never for these combinations.

### 2026-12-15 — execution audit (reviewer gap: can the backtest's entry price really be bought?)
research/execution_audit.py: for uptrend_rebreak in the fair-test universe, both windows, the opening gap of the entry
session vs the previous close in bands (<5%, 5-10%, 10-20%, 20-29%, 29%+ near the daily limit) with mean net per band
and the mean without gaps over 10% and 20%. Diagnostic; no rule changes.

### 2026-12-15 — discovery: holdout loader bug, corrected before reading a full holdout
The discovery run's holdout used only 2022-08..2022-10 (12 weeks, 4,567 samples, all a falling market): the window
loader for 2019-22 had changed exploratory_events' START/END, and the holdout load inherited them. The three frozen
rules (each: low 60-session volatility <= 3.07% daily, plus 20w line slope >= -1.6% over 4 weeks, or close >= 2.8% above
the 20w line, or 26-week return >= -7.9%) and their cut values stay exactly as discovered. They are re-evaluated once on
the full 2022-08..2026-11 holdout (--holdout-only). The partial result is kept in the file as holdout_first_run_partial.
Result (execution_audit_adjusted.json): entries opening >= 5% above the previous close are 3.1% (2022-26) and 2.3%
(2020-22) of trades; none at the daily limit; removing gaps over 10% or 20% moves the mean net by <= 0.05%p
(2022-26 -0.07% -> -0.09%; 2020-22 +1.51% -> +1.47%). Entry-price realism does not change the conclusions.

### 2026-12-15 — result: data-led discovery — ALL THREE FROZEN RULES PASS the full holdout (2022-08..2026-11)
Holdout: 120,994 weekly samples, mean net -0.48%. Each rule = 60-session daily volatility <= 3.07% plus:
  20w line slope >= -1.6% (4 weeks)   n 29,285  net +0.88%  excess +0.84%p  p 0.0005  excess > 0 in 5/5 years
  close >= 2.8% above the 20w line    n 18,091  net +0.81%  excess +0.82%p  p 0.0005  5/5 years
  26-week return >= -7.9%             n 28,550  net +0.74%  excess +0.75%p  p 0.0005  5/5 years
Hit rate ~46%; the edge is small (about +0.8%p per trade after the 0.5% cost) and resembles the published low-volatility
and trend effects, not the owner's rise-and-settle measures (none ranked in the top 3). Caveats: overlapping weekly
samples (30-session holds) make p optimistic; 2022-26 was seen in other studies. Next: the flag is recorded on every
forward-log entry (frozen now: volatility <= 3.07% and 20w slope >= -1.6%), and the briefing shows it.

### 2026-12-16 — PRE-REGISTERED: owner's "rise, settle, re-ignite" (from five chart examples; written before results)
Owner pointed to weekly charts: 지씨지놈 (2026-09), 한라캐스트, 클로봇, 미래에셋벤처투자 (week ending 2026-11-27), and
삼성전기 as "only slightly" a candidate. Common features measured on raw weekly data: one rise of 45-133% from a low,
a settle that gave back 40-132% of it, then a week with turnover 3.6-7.1x the prior three weeks, a close up >= 10%,
and the close between -32% and +13% of the earlier peak. 삼성전기's turnover was only 1.7x.
Rule rise_settle_reignite (research/exploratory_reignite.py): base = lowest low of weeks i-25..i-10; peak after it up to
i-1 with rise >= 40%; lowest low after the peak gives back >= 35% of the rise; week i turnover >= 3x the mean of weeks
i-3..i-1 and close >= 1.10 x week i-1 close; close <= 1.15 x peak; 8-week cooldown. On the case data it fires on the
four strong examples in exactly the owner's weeks and not on 삼성전기 (checked before any outcome was looked at).
Test: fair re-test universe and matched controls, both windows. PASS if in BOTH windows mean net > 0 and it beats its
matched controls (block p < 0.05); weekly -10% primary, -7% reported.
Caveats: the rule is drawn from five 2026 examples that all follow the same market low (late July 2026), and 2022-26
contains them; 2020-22 is the cleaner check. Liquidity floor 3bn/day excludes small cases such as 지씨지놈 in 2026-09.

### 2026-12-16 — result: rise_settle_reignite — NOT PASSED
research/status/exploratory_reignite_adjusted.json (liquid universe, weekly -10%):
  2022-08..2026-11  n 2,984  mean -0.91%  vs matched controls -0.11%p (p 0.62); by year -1.5, -0.1, +0.4, -1.5, +1.5 %p
  2020-04..2022-07  n 2,729  mean -0.02%  vs matched controls +0.18%p (p 0.35)
(-7% stop similar.) The pattern fires often (about 13 per week in liquid stocks) and does no better than stocks with the
same volatility and turnover; only 2026 is positive, consistent with the examples reflecting this year's market.
Past outcomes of the rule on the example stocks: 지씨지놈 2026-09-18 +20%, 한라캐스트 2026-09-18 -20.7%, 클로봇
2025-05-16 -15.1% and 2025-08-29 +20%, 미래에셋벤처투자 2026-01-30 +20%.

### 2026-12-16 — PRE-REGISTERED: owner's "theme rise, then quiet within a month" (written before results)
Owner: e.g. the robot theme this week; a stock rises with its theme and within a month goes quiet — the quiet state
itself is the signal (not the later volume burst, which rise_settle_reignite tested). research/exploratory_theme_quiet.py:
rise >= 30% from the lowest low of weeks i-12..i-3 to a peak at most 5 weeks before week i; quiet = mean turnover of
weeks i-1..i at most half the largest weekly turnover of the rise, week i range <= 12% of the close and close within
+-5% of the prior week; holds at least half of the rise. Theme (no named-theme history exists): the 10 most co-moving
liquid stocks (weekly-return correlation over the previous 26 weeks, refreshed every 13 weeks, past data only) have a
median 8-week return >= +10%. Primary rule theme_quiet; quiet_after_rise (no theme condition) reported. Same universe,
controls and PASS rule as the fair re-test (both windows: mean net > 0 and beats matched controls, block p < 0.05).
Numbers (30%, 5 weeks, half, 12%, 5%, 10 peers, +10%) set from the owner's description, not from data.

### 2026-12-16 — result: theme rise then quiet — NOT PASSED (passes 2020-22 only)
research/status/exploratory_theme_quiet_adjusted.json (liquid universe, weekly -10%; mean net / vs matched controls / p):
  theme_quiet       2022-08..2026-11  n 1,261  -1.75%  +0.10%p (0.42)    2020-04..2022-07  n 1,293  +1.61%  +1.02%p (0.013)
  quiet_after_rise  2022-08..2026-11  n 4,582  -0.87%  +0.06%p (0.41)    2020-04..2022-07  n 4,981  +0.59%  +0.25%p (0.16)
The theme condition quadrupled the edge over quiet-alone in 2020-22 but neither works in 2022-26. Recorded as a
forward-log candidate only; named-theme screenshots (research/theme_log.json) will be compared going forward.
Also added 2026-12-16: research/theme_log.json, owner-supplied named daily themes (first day 2026-12-14).

### 2026-12-16 — forward log: owner's own picks, two owner-described rules, named-theme flag
Owner agreed to log the new rules but worried his concept could be diluted by translation. So the forward log now has:
  owner_pick            stocks the owner names as candidates (research/owner_picks.json, with the date named);
                        entry next session's open, same exits. This tests his eye directly, untranslated.
  rise_settle_reignite  exactly exploratory_reignite.check; signals from the week ending 2026-12-18
  quiet_after_rise      exactly exploratory_theme_quiet.quiet_check; same start (the co-movement theme is not computed
                        live; instead every new pending entry records named_theme = owner-supplied themes that listed
                        the stock within the previous 30 days, from research/theme_log.json)
Comparison later: owner_pick vs these rules vs random stocks, once each has 30+ closed entries.

### 2026-12-16 — "한국피아이엠형" discovery (pre-registered, written before any run)
Owner: "이런 종목을 발굴하라" after 한국피아이엠 rose from his 11/24 breakout buy (49,350) to ~110,000 on 12/16.
All confirmed breakouts of the owner's rule (exploratory_breakout.triggers) lose on average (exposed 2021-26 run), so the
question is what separates the ones that work. research/exploratory_kpi_like.py: sample = every confirmed breakout in
common shares, decided at the trigger-day close, entry next open, +20% / weekly -10% / 30 sessions, cost 0.5%. Random
baseline = mean net of up to 200 random common shares (20-session turnover >= 1bn) entering the same day; excess = net
minus it. 12 features known at the trigger close: surge, log turnover, day return, close vs box high, box range,
drawdown, log base turnover, 60-session volatility, prior 60-session return, upper wick, market turnover rank,
close vs 60-session average. Discovery on 2020-04..2022-07 (quintiles, single ranges and pairs, n >= 150, top 3 by t),
frozen, then 2022-08..2026-11 once. Pass: mean net > 0, mean excess > 0, week-block bootstrap p < 0.05/3.
Caveat: 2022-26 breakouts were seen in earlier owner-rule studies (not these features). The forward log stays the judge.

### 2026-12-16 — long-cycle rise / settle / re-ignite (pre-registered, written before any run)
Owner sent the 한국피아이엠 weekly chart (low 11,300 2025-09-01, high 178,400 2026-03-09, ~9 quiet months, volume
breakout 2026-11, 104,500 on 12/16 15:15). The 26-week rise_settle_reignite rule cannot see a first rise that long ago.
research/exploratory_reignite_long.py, weekly bars, week i: base = lowest low of weeks i-78..i-20; peak = highest high
after the base up to week i-12, rise >= 100%; gave back 50%..<100% of the rise (settle stays above the base); week i
turnover >= 3x the mean of weeks i-3..i-1 and close >= +10% on the week; close <= peak; 8-week cooldown. Entry next open,
same exits, liquid universe, matched / trend_only controls and block bootstrap as rise_settle_reignite, both windows.
Pass as before: mean > 0 and beats matched controls in both windows. Thresholds are round numbers chosen from one chart,
in-sample for 2026; signals need 79 weeks of history so each window's first ~1.5 years have none.

### 2026-12-16 — "한국피아이엠형" discovery result
All confirmed breakouts: 2020-22 n 9,176, mean net +0.75%, excess +0.01%p; 2022-26 n 17,975, -0.83%, excess -0.30%p.
Frozen rules (2020-22 cuts) on 2022-26, alpha 0.0167:
1. base 20-session turnover <= 10^8.484 (~3.05억) and prior 60-session return -9.2%..+9.9%: n 3,217, +0.08%, excess +0.38%p, p 0.124 — fails.
2. base turnover <= ~3.05억 and trigger-day return <= +13.0%: n 5,372, +0.70%, excess +1.14%p, p 0.0005 — passes.
3. base turnover <= ~3.05억 and close <= box high +7.5%: n 5,410, +0.62%, excess +1.05%p, p 0.0005 — passes.
Rules 2 and 3 overlap heavily. Net by year (rule 2): 2022 -0.8%, 2023 +1.7%, 2024 -0.8%, 2025 +2.8%, 2026 -1.1%;
excess positive every year (2026 +0.2%p). Hit rate ~42%. The edge sits in very thin stocks where a 0.5% cost is
optimistic, and it is not what 한국피아이엠 looked like (its 2025-09 base turnover ~10.7억, big-money breakout).
Big-turnover breakouts were not selected, i.e. they did not beat random in 2020-22.
Forward log: rules 2 and 3 added as breakout_small_calm / breakout_small_near, cuts frozen, signals from 2026-12-16,
entry next session's open, same exits.

### 2026-12-16 — long-cycle rise / settle / re-ignite result: fails
2022-26: n ~1,140, mean -0.81% (w10), matched difference +0.03%p (p 0.49), trend_only -0.56%p.
2020-22: n ~1,180, mean -1.00%, matched -0.09%p (p 0.57), trend_only +0.06%p. w7 the same. No year stands out.
한국피아이엠 fired on the week of 2026-10-30 (-19.3%, weekly stop); the 11/27 breakout that worked was blocked by the
8-week cooldown. 클로봇 2026-08-07 -15.3%, 미래에셋벤처투자 2026-08-14 +0.1%. Recorded, not re-tuned.

### 2026-12-18 — PRE-REGISTERED: owner's rise-and-settle + calm trend + market green together (owner: "합친 시험 돌려봐")
research/exploratory_combined.py. Sample = exploratory_discovery.sample (liquid common shares, every week, entry next
open, +20% / weekly -10% / 30 sessions, excess vs the mean of all samples entering the same day).
owner2 = rise >= 40% and gave back >= 35% of it (same numbers as rise_settle_reignite); calm = frozen 2026-12-15 cuts;
green = M3 and M5 both true at the session before entry. Judged: owner2 & calm & green; passes if in BOTH windows
n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05. Seven other cohorts reported, not judged.
calm's cuts come from 2020-22 (in-sample there); the market rules were studied on these windows before.

### 2026-12-18 — combined test result: judged cohort FAILS
owner2 & calm & green: 2020-22 n 3,961, +1.45%, excess +1.12%p, p 0.002 (pass); 2022-26 n 2,879, +1.00%, excess +0.07%p,
p 0.40 (fail; 2024 -0.9%, 2026 -1.3%). Reported, not judged: calm alone +0.88% / +0.84%p (2022-26) and +0.49% / +0.80%p;
owner2 & calm +0.64% / +0.46%p and +0.81% / +0.93%p (both p 0.0005, below calm alone in 2022-26); owner2 alone
-0.92% / -0.40%p and +0.85% / -0.06%p; green alone raises the net in 2022-26 (+0.85% vs -0.48%) but not in 2020-22
(+0.23% vs +0.66%) and its excess is negative in both, i.e. it lifts all stocks alike rather than picking better ones.

### 2026-12-18 — PRE-REGISTERED: 한국피아이엠 look-alike shapes (owner: "한국피아이엠처럼 12월 4주 정도 되는 모양을 찾으면")
research/exploratory_lookalike.py. Template research/templates/kpi_20261204.json = 한국피아이엠 weekly closes and
turnover 2025-09-05..2026-12-04 (66 weeks: bottom, first rise, settle, quiet, 11/24 breakout and the week after).
Similarity per stock-week = mean of the correlations of log close and log(1+turnover) paths over the same 66 weeks.
Outcomes from exploratory_discovery.sample (liquid common shares, next open, +20% / weekly -10% / 30 sessions, excess
vs same-day mean); 한국피아이엠 excluded. Judged: similarity >= 0.80; pass if in BOTH windows n >= 30, mean net > 0,
mean excess > 0, week-block p < 0.05. Deciles reported. One template from one winner; the 2022-26 window contains it.

### 2026-12-18 — look-alike result: FAILS (no stock-week ever reached the 0.80 cut)
Judged cohort n = 0 in both windows (the top decile starts at similarity 0.30 in 2022-26 and 0.36 in 2020-22). Closer
resemblance did not help: 2022-26 deciles all between -1.0% and -0.1% net, most similar decile -0.7% (excess -0.06%p);
2020-22 the most similar decile was the worst (-1.4% net) and the least similar the best (+3.5%). Latest week
(2026-12-11, raw prices) closest similarity only 0.70 (아이티센글로벌, 레인보우로보틱스, 그래피 ...): watch list only.
Owner picks 2026-12-18 (클로봇, 현대힘스) recorded in research/owner_picks.json before any outcome.

### 2026-12-18 — PRE-REGISTERED: owner hypothesis v3 (owner's own answers, before any run)
research/exploratory_owner_v3.py. Owner: settle "30%" = at least 30% off the first rise's peak, deeper allowed ("가");
buy = the first big breakout week ("57,300에 가깝지", 한국피아이엠 11/23 week), the 5/10/20 cross follows. Weekly week i:
①② a peak in weeks i-26..i-2 at least 40% above the lowest low of the 12 weeks up to it, then a low at least 30% under
that peak before i; ③ mean turnover of the 4 weeks before i <= mean of the 26 weeks before i; ④ close above the
highest high of the 4 weeks before and turnover >= 3x their mean. Judged A = ①②③④, entry next open; passes if in
BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05. Reported only: ④ alone; B = cross week
(5w above 10w and 20w, still under 60w, within 3 weeks) with and without ①②③. Sanity check before the run (raw
case_check weeks): 한국피아이엠 11/27 week fires A (the owner's model case); the definitions were set from his answers
and this one example, not from outcomes. Latest-week signals are a watch list only.

### 2026-12-18 — owner hypothesis v3 result: FAILS
A (①②③④, entry next open): 2022-26 n 2,216, -1.27% net, excess -0.57%p, hit 37.9%, reached +20% 34.1% (all samples
28.2%), p 0.88; 2020-22 n 1,961, +0.20%, excess -0.48%p, p 0.85. By year (2022-26): 2022 -6.3%, 2023 +0.4%, 2024 -3.1%,
2025 -0.1%, 2026 -0.6%. Reported only: B (cross week) -1.89% / -0.84%p and +1.79% / +0.95%p (p 0.19); breakout+volume
alone -0.78% / -0.55%p and +0.35% / -0.13%p. The setup reaches +20% more often but hits the -10% stop more often too.
Volume threshold (3x the prior 4 weeks) was fixed before the run; any size-dependent threshold would be a new test.

### 2026-12-18 — PRE-REGISTERED: owner hypothesis, large stocks only (second try after v3 failed)
research/exploratory_owner_large.py. Owner asked how to set the volume surge for big stocks and asked for a separate
test. Large = top 200 common shares by mean weekly turnover of the 26 prior weeks, in the signal week. Same ①②③④
and entry as v3 A, with the surge set to 1.5x the 4 prior weeks (삼성전기 12/04 week = 1.51x; one number, set before
any run). Judged A_large; stricter because it follows a failure: BOTH windows n >= 30, mean net > 0, mean excess > 0,
week-block p < 0.01. Reported only: large stocks with breakout + 1.5x alone, and large stocks under the 3x rule.

### 2026-12-18 — large-stock result: FAILS
A_large: 2022-26 n 929, -1.61% net, excess -1.03%p, hit 38.9%, p 0.94 (2022 -12.0%, 2023 +1.5%, 2024 -1.9%, 2025 +2.1%,
2026 -5.4%); 2020-22 n 521, -0.57%, excess -2.19%p, p 0.998. All large stocks: +0.09% / +0.49%p and -0.05% / -0.87%p.
Reported only: breakout + 1.5x alone +0.08% / +0.20%p and -0.14% / -1.19%p; 3x rule -1.49% / -0.67%p and -0.16% / -2.05%p.
In large stocks the setup did worse than holding any large stock in both windows.

### 2026-12-18 — PRE-REGISTERED: owner's earnings + bottom + volume idea
research/exploratory_owner_earn.py. Owner: "실적이 좋아지는 거야. 그리고 거래 대금이 뜬 거지. 5일선이 바닥에서 뚫을 준비";
he chose the weekly 5-week line about to break the 10/20-week lines, and earnings = operating profit up YoY or turned
positive. Week i: 26-week lowest low within the last 9 weeks; 5-week line rising, under the higher of the 10/20-week
lines and within 10% of it (10% set so his model case 한국피아이엠 12/04 week counts; checked on raw case weeks, before
any run); a volume week in i-3..i (3x the 4 prior weeks, 1.5x for top-200 stocks, both frozen earlier today); earnings
improving by week i's Friday (dart_multi, unverified; unknown = not improving). Judged all four; BOTH windows n >= 30,
mean net > 0, mean excess > 0, week-block p < 0.05. Reported only: technical part alone and with earnings not improving.
This is the fourth owner-hypothesis test today (v3, large stocks, look-alike all failed).

### 2026-12-18 — PRE-REGISTERED: owner's idea with the golden cross (his clarification, before any result)
Owner: "그러니까 내 말은 골든 크로스를 얘기하는 거야." research/exploratory_owner_gc.py = exploratory_owner_earn with the
"about to cross" condition replaced by the cross week: 5-week line above both the 10- and 20-week lines, not above the
higher of them the week before, still under the 60-week line. Bottom, volume, earnings, entry, exits and pass rule
unchanged. This is now the judged version of his idea; the "about to cross" run already started is my reading and is
reported for comparison. Sanity check (raw case weeks): 한국피아이엠 fires the 12/11 week.

### 2026-12-18 — earnings + bottom/cross runs: BUG, judged groups empty; re-run with the same definitions
Both runs (exploratory_owner_earn 11:06 UTC, exploratory_owner_gc 11:09 UTC) passed the market-prefixed code
("KOSPI:009150") to the dart_multi lookup, which keys on the bare code, so every stock read as "not improving" and the
judged groups had n = 0. Fixed (earn_of strips the prefix, with a test); definitions unchanged; both re-run once.
Technical part alone from those runs (unaffected by the bug): about-to-cross 2022-26 n 4,367, -1.79% / -1.02%p, 2020-22
n 2,737, -0.83% / -1.21%p; golden cross 2022-26 n 1,229, -0.97% / -0.69%p, 2020-22 n 529, +0.55% / -0.70%p.

### 2026-12-18 — owner's earnings + bottom + golden cross (re-run after the bug fix): FAILS
Judged (bottom & golden cross & volume & earnings improving): 2022-26 n 389, -0.97% net, excess -0.42%p, hit 39.6%, p 0.71
(2022 -2.4%, 2023 -0.7%, 2024 -3.6%, 2025 +1.0%, 2026 +0.7%); 2020-22 n 180, +0.33%, excess -1.02%p, p 0.78.
Same technical part with earnings not improving: -0.97% / -0.82%p and +0.67% / -0.54%p, i.e. earnings made no difference.
Reported only, "about to cross" (my first reading): with earnings -1.99% / -1.02%p and -0.68% / -0.96%p.

### 2026-12-19 — PRE-REGISTERED: a theme's second wave (owner's words, before any run)
Owner: "로봇테마가 이주에서 4주전에 떳어 그리고 두주삼주 떨어지고 다시뜨는거지 그런테마속에서 찾는거는?"
research/exploratory_theme_wave2.py. Theme = the stock plus its 10 most co-moving liquid stocks (as exploratory_theme_quiet;
no named-theme history). On the group's equal-weight weekly index: a peak 3 or 4 weeks before week i that is >= 15% above
the lowest of the 4 weeks before it; index at i-1 at least 5% under that peak; index up >= 5% in week i. Stock: up >= 5%
in week i on more turnover than week i-1. Judged wave2; theme-only version reported. Entry next open; exploratory_discovery
sample and exits; pass = BOTH windows n >= 30, mean net > 0, mean excess > 0, week-block p < 0.05. Related but different
from the 2026-12-16 theme_quiet test (that one bought the quiet week; this buys the theme's second rise).

## 2026-12-19 사전등록: 골든크로스 + 실적 + 거래대금 + 테마 조합 (exploratory_gc_combo)
- 주인 말: "골든크로스에 실적+거래대금증가+테마는? 순서는 너가 괜찮은 순서로 실험 후 제일 나은 수익선에서 찾아"
- 기본 G: 그 주에 5주선이 10·20주선 둘 다 위로 처음 올라선 주. E: 그 주 금요일까지 공시된 영업이익 전년 대비 증가 또는 흑자전환.
  V: i-3..i 안에 거래대금이 직전 4주 평균의 3배 이상(그 주 상위 200 큰 종목은 1.5배). T: 같이 움직이는 종목 10개의 8주 수익률 중간값 +10% 이상.
- 조합 8개: G, GE, GV, GT, GEV, GET, GVT, GEVT. 모두 두 구간에서 보고함.
- 고르기는 2020-04..2022-07에서만 함: 표본 30건 이상 가운데 초과수익 t값이 가장 큰 조합 하나.
- 그 하나를 2022-08..2026-11에서 한 번만 판정함: 표본 30건 이상, 평균 순수익 > 0, 초과 > 0, 주 묶음 p < 0.05면 통과.
- 진입은 다음 날 시가. +20% / 주간 −10% / 30거래일, 비용 0.5%.

### 결과 (2026-12-19): 테마 2차 상승 (exploratory_theme_wave2) — 불합격
- 판정 대상 wave2, 2022-08..2026-11: n 261, 평균 순수익 +0.06%, 초과 +1.04%p, p 0.28 → 불합격 (p ≥ 0.05).
- 2020-04..2022-07: n 211, −3.04%, 초과 −2.04%p.
- 테마만(종목 조건 없음): 2022-26 −0.42% / −0.04%p, 2020-22 −2.82% / −2.28%p.
- 최근 신호: 12/4 주에 반도체 장비·부품주 29개 (유니셈, 제우스, 엑시콘, 테스, 두산테스나 등). 검증되지 않은 원자료임.

### 결과 (2026-12-19): 골든크로스 조합 (exploratory_gc_combo) — 불합격
- 2020-22에서 고른 조합: GE (골든크로스 + 실적). 2020-22: n 2,257, +0.96%, 초과 +0.47%p, t 1.63.
- 2022-26 한 번 판정: n 2,788, −0.74%, 초과 +0.16%p, p 0.30 → 불합격 (평균 순수익 ≤ 0, p ≥ 0.05).
- 2022-26 나머지(보고만): G −0.76%, GV −1.02%, GT −2.20%, GEV −0.70%, GET −2.75%, GVT −2.34%, GEVT −3.04%. 테마(T)를 붙이면 두 구간 모두 초과가 나빠짐.

## 2026-12-20 사전등록: 조용한 추세 + 사장님 조건 섞기 (exploratory_calm_mix)
- 사장님 말: "새로운 조합을 보여줘"
- C = 조용한 추세(2026-12-15 고정 기준), E = 실적 개선, G = 골든크로스 주, V = 거래대금 터진 주 (앞 시험과 같은 정의).
- 판정 대상은 C+E 하나: 두 구간 모두 n ≥ 30, 평균 순수익 > 0, 초과 > 0, p < 0.05, 그리고 초과가 C 혼자보다 커야 통과.
- 보고만: C, C+G, C+V, C+E+G, C+E+V. 주의: C 기준은 2020-22에서 찾은 것이라 그 구간은 표본 안.

### 결과 (2026-12-20): 조용한 추세 섞기 (exploratory_calm_mix) — 판정 대상 C+E 불합격
- C+E: 2020-22 n 14,802, +0.34%, 초과 +0.84%p (C +0.80%p보다 높음); 2022-26 n 13,258, +0.67%, 초과 +0.74%p (C +0.84%p보다 낮음) → 불합격.
- 보고만 (판정 아님): C+G (조용한 추세 + 골든크로스 주) 2020-22 n 1,703, +1.26%, 초과 +1.35%p, p 0.0005; 2022-26 n 1,851, +1.37%, 초과 +1.49%p, p 0.0005.
  C+E+G 2020-22 +0.88% / +1.35%p, 2022-26 +1.30% / +1.58%p. C+V, C+E+V는 C와 비슷하거나 낮음.
- C+G는 사후에 본 것이라 증명이 아님. 앞으로 기록(forward log)에서만 확인할 것.

## 2026-12-21 기록 추가 (사장님 요청 "응 둘 다 기록에 넣어줘")
- forward log에 두 규칙 추가, 기준 고정:
  - researcher_theme_list: 연구자의 주간 테마+가설 목록(owner_theme_pick short_list) 전체. 신호일 = 목록의 주와 목록을 만든 날(한국 날짜) 중 늦은 날, 진입은 그다음 거래일 시가.
  - owner_reject: 사장님이 뺀 종목(owner_picks.json rejections). 신호일 = 빼신 날, 진입은 다음 거래일 시가.
- 출구와 비용은 다른 규칙과 같음. 비교: 사장님 고른 종목(owner_pick) vs 뺀 종목 vs 연구자 목록 전체, 각 30건 이상 끝난 뒤.
- 테마 흐름표와 목록은 매주 토요일 오전에 자동으로 새로 만듦.
- 주의: 12/21 진입분(목록 12/20 작성, 뺀 종목 12/19)은 이미 장이 열린 뒤 기록함. 진입가는 12/21 시가로 정해지며 그 뒤 가격을 보지 않고 정한 것.

## 2026-12-21 사전등록: +20% 달성 16개의 공통점 (exploratory_winners16)
- 사장님 말: "그 18개인거 공통점이있지않아?" → "응 시험해봐"
- 공통점은 결과를 보고 찾은 것이며, 시험 전에 여기서 고정함: V2 돌파 주 거래대금 ≥ 직전 10주 평균의 2배, P60 첫 상승 ≥ 60%, L 업종 대장 (기록과 같은 정의, 현재 업종을 과거에 적용). 하루 거래대금 20억 이상은 표본 조건(30억)으로 이미 충족.
- 판정은 V2+P60+L 하나: 두 구간 모두 n ≥ 30, 평균 순수익 > 0, 초과 > 0, 주 묶음 p < 0.05. 하나씩, 둘씩은 보고만.

## 2026-12-21 사전등록: 사장님 가격 기준으로 사장님 시험 다시 계산 (exploratory_filtered)
- 사장님 말: "그렇게되면 기준이달라지니 다시 내 가설을 계산해볼래? 여태내가 너에게준 시험들"
- 다시 돌리는 시험(정의·판정 기준 그대로): owner_v3, owner_large, owner_earn(준비), owner_gc(실적+바닥+골든크로스), gc_combo(8조합, 고르기는 2020-22에서만), theme_wave2, lookalike.
- 바뀌는 것은 표본 하나: 신호일(진입 전날)의 조정 전 종가 ≥ 3,000원이고 시가총액(조정 전 종가 × KRX 상장주식수) ≥ 1,000억 원인 종목·주만 남김. 상장주식수가 없는 날은 뺌.
- 결과는 *_filtered.json에 따로 쓰고 원래 결과는 그대로 둠. 시험이 7개라 하나쯤은 우연히 통과할 수 있음을 결과와 함께 밝힘.

### 결과 (2026-12-21): +20% 달성 16개의 공통점 (exploratory_winners16) — 불합격
- V2+P60+L: 2020-22 n 3,437, +0.78%, 초과 −0.44%p, p 0.89; 2022-26 n 5,457, −0.72%, 초과 −0.32%p, p 0.83 → 불합격.
- 하나씩(V2, P60, L)과 둘씩 모두 두 구간에서 초과가 0 이하. 일주일 16건에서 본 공통점은 과거에 이어지지 않음.

### 결과 (2026-12-21): 가격 기준 재시험 (exploratory_filtered) — 6개 모두 불합격, owner_gc는 다시 돌리는 중
표본 212,323 중 176,537 남음 (3,000원·1,000억 이상). 2022-26 / 2020-22, 평균 순수익 / 초과:
- owner_v3 A: −1.36% / −0.42%p (p .78); −0.12% / −0.67%p. 불합격.
- owner_large A_large: −1.72% / −1.09%p; −0.79% / −2.34%p. 불합격.
- owner_earn 준비(실적 포함): −2.07% / −1.00%p; −1.58% / −1.44%p. 불합격.
- gc_combo: 2020-22에서 고른 조합 GE (+0.62% / +0.27%p, t 최대), 2022-26 −0.73% / +0.40%p, p .10. 불합격.
- theme_wave2 wave2: +0.24% / +1.13%p (p .21); −2.75% / −1.99%p. 불합격.
- lookalike: 판정 대상 없음(원래와 같음), 닮은꼴 상위도 기준 미달.
- 참고(판정 아님): 가격 기준을 통과한 전체 표본은 2022-26 초과 +0.23%p (p < .001), 2020-22 초과 −0.15%p. 두 구간 방향이 다름.
- owner_gc는 실행 오류(모듈에 main 없음)로 다시 돌림. 오류 수정만 했고 정의는 그대로.

## 2026-12-21 사전등록: 오르는 이유 찾기 2판 (exploratory_reasons)
- 사장님 말: "계속경우의수를 생가가고 오르는 종목의 이유를 가져와 그럼 교집합이 생길거고 그러한 이유들이 내 가설들과 비슷하거나 말이된다면 더 깊이파고들어서 생각해네 그리고 적용해서 성공확률을 높여라"
- 2026-12-15 발견 시험과 같은 방식(하나 또는 둘의 조합, 5분위 범위, 300건 이상, 초과수익 t값 순)에 이유 3개 추가: 실적, 업종 대장, 같이 움직이는 종목의 8주 흐름. 사장님 가격 기준(3,000원·1,000억) 적용.
- 2020-22에서만 골라 상위 5개를 기준값까지 고정. 확인은 두 번 따로, 각 한 번: 2022-08..2024-07, 2024-08..2026-11. 두 번 모두 평균 순수익 > 0, 초과 > 0, p < 0.01(=0.05/5)이어야 통과.
- 고른 규칙마다 사장님 가설 어느 점과 닮았는지 적어 둠 (읽기용, 판정과 무관).

### 결과 (2026-12-21): 오르는 이유 찾기 2판 (exploratory_reasons) — 5개 중 1개 통과
후보 25,455개 비교, 2020-22에서 상위 5개 고정. 다섯 개 모두 '조용함'(60일 변동성 ≤ 2.3~2.9%)을 포함. 실적·대장·테마 흐름은 상위 5에 없음.
- 통과: 26주 고점 뒤 3주 이상 + 변동성 ≤ 2.298% (사장님 ③ 잠잠한 기간과 닮음).
  2022-24 n 5,937, +0.30%, 초과 +1.18%p, p .0005; 2024-26 n 3,391, +2.67%, 초과 +1.51%p, p .0005. (고른 구간 2020-22: −0.17%, +0.86%p)
- 불합격(2022-24 평균 순수익 ≤ 0 때문, 초과는 +0.4~0.85%p): 20주선 방향+조용함, 바닥 대비+조용함, 26주 수익률+조용함, 20주선 위+조용함.
- 가격 기준 재시험 마지막 owner_gc: 2022-26 −1.50% / −0.44%p, 2020-22 −0.15% / −1.27%p. 불합격.
- forward log에 quiet_peak_calm 규칙 추가(기준값 고정, 2026-12-25 주 신호부터, 가격 기준 포함).

## 2026-12-22 — 알바트로스 손절 (pre-registered, exploratory)
Owner: "알바트로스 손절 시험해봐". Rules from a public summary of 성필규 『돈을 이기는 법』(원문 미확인): 5일선 깨지면 매도, -5% 절반, -10% 나머지.
Same entries for all policies (discovery sample + owner price rule ≥3,000원 & ≥1,000억). +20% target, 30 sessions, 0.5% cost per sold part, stop-first.
Policies: base (weekly -10%), alb_stops (-5% half / -10% rest, intraday), alb_full (alb_stops + close < 5-day avg → next open), ma5_only.
Cohorts: all; quiet_peak_calm. Pass: mean net above base in 2020-04..2022-07 AND 2022-08..2026-11, and 2022-26 paired-difference week-block p < 0.05 (all cohort).
Module: research/exploratory_albatross.py. Result (2026-12-22, run 50906858913): ALL FAIL vs base.
- all, 2020-22 / 2022-26 mean net: base +0.41% / -0.36%; alb_stops +0.04% / -0.39%; alb_full -0.53% / -0.43%; ma5_only -0.53% / -0.42%.
- quiet_peak_calm 2022-26: base +1.16% (win 48%); alb_stops +0.57% (win 40%); alb_full -0.41%; ma5_only -0.42%.
- Albatross stops shrink average loss (-12.2% -> -7.3%) and worst case, but cut winners (target rate 28% -> 24%); the 5-day-line exit sells after ~2 sessions and almost never reaches +20%.

## 2026-12-22 — 단타 (pre-registered, exploratory)
Owner: "내기준으로 단타를한다면?" / "응 단타 시험해봐". Daily bars only: morning/afternoon trading is not testable.
Same entries as the albatross test (discovery sample + owner price rule). Policies: base (+20% / weekly -10% / 30), day_open_close,
close_bet_sig (signal-day close -> next open; slight look-ahead), close_bet_next, hold1/3/5, t5_h5 (+5%/-5%, 5 sessions), t10_h10 (+10%/-5%, 10).
Pass: mean net per trade above base in both 2020-04..2022-07 and 2022-08..2026-11, and 2022-26 paired p < 0.05 (all cohort).
Net per holding session reported for information only. Module: research/exploratory_daytrade.py.
Result (2026-12-22, run 50915932839): ALL 8 FAIL. Every short policy has negative mean net in both periods and both cohorts.
- all 2022-26: base -0.39%; day_open_close -0.61%; close_bet_sig -0.44%; close_bet_next -0.27% (p .38); hold1 -0.73%; hold3 -0.57%; hold5 -0.62%; t5_h5 -0.61%; t10_h10 -0.52%.
- quiet_peak_calm 2022-26: base +1.16% (win 48%) vs every short policy -0.30%..-0.58% (win 25-43%).
- One-day moves average about +-1-3%, so the 0.5% round-trip cost takes most of the edge.

## 2026-12-22 — 손절 기준 표 (pre-registered, exploratory)
Owner: "그럼 -몇프로 손절을 기준으로해야 20%이상먹을확률이 몇이야". Same entries (discovery sample + owner price rule), +20% target, 30 sessions.
Stops: intraday -3/-5/-7/-10/-15/-20%, weekly close -3..-20% (house rule weekly -10%), none. Reported: P(+20%), P(stopped), win/loss, mean net.
Selection: best 2020-22 mean net (all cohort) frozen, reported on 2022-26; beats house rule only if 2022-26 mean net higher with paired p < 0.05.
Module: research/exploratory_stop_grid.py.
Result (2026-12-22, run 50919671952): chosen on 2020-22 = none (no stop, +0.72%); 2022-26 none -0.29% vs house weekly_10 -0.22% -> does NOT beat the house rule.
- P(+20%) 2022-26 all: daily -3% 11.8%, -5% 16.9%, -7% 20.7%, -10% 24.6%, -15% 27.9%, -20% 29.5%; weekly -10% 28.3%, -20% 30.4%; none 30.6%.
- quiet_peak_calm P(+20%) is 9-15% for every stop; 2022-26 mean net rises with wider stops (weekly_10 +1.18%, weekly_20 +1.42%, none +1.45%) but 2020-22 is about 0 for all; not part of the pre-registered judgment.
- Wider stops raise P(+20%) only a little and enlarge losses: worst trade 2022-26 none -91.7%, weekly_10 -83.3%, daily_10 -79.5%.

## 2026-12-22 — 알려진 돌파 알고리즘 대조 (pre-registered, exploratory)
Owner: "지금 이안에서 분명 공통된규칙이있을거야 다른 깃허브나 다른 자료를 찾아서 매칭시켜봐 알고리즘을 찾아야해".
Descriptive first (forward log, 26 of 176 reached +20% by 2026-12-21; 16 of them entered 2026-12-14): winners had larger prior rise
(pop median 85% vs 65%), higher 60-day volatility (6.2% vs 4.4%), turnover on the signal week 2.2x vs 1.0x, RS 77 vs 67, more
turnover (21억 vs 10억). One-week sample: not evidence.
Rules tested (weekly approximations of public screeners: Minervini Trend Template TT, TT + breakout TT_BO, Qullamaggie breakout QM,
Weinstein stage-2 ST2, and the Dec-2026 winners' profile WIN26) — exact definitions in research/exploratory_known_algos.py docstring.
Same sample/exits as discovery + owner price rule. Pass: mean net > 0 and excess > 0 in both 2020-22 and 2022-26, 2022-26 p < 0.01.
Result (2026-12-22, run 50934418448): ALL 5 FAIL. Mean net / excess, 2020-22 | 2022-26:
- TT n 12,480 | 15,671: +0.33% / -0.24%p | +0.51% / +0.91%p (p .0005) — fails on 2020-22 excess.
- TT_BO n 2,369 | 3,167: +0.62% / +0.13%p | +0.54% / +0.91%p (p .019) — closest; fails only on p (< .01 needed).
- QM n 137 | 215: +0.47% / +0.83%p | +0.09% / -0.29%p.  ST2: -1.19% | -1.54%.
- WIN26 n 2,528 | 3,627: +0.56% / -1.27%p | -1.77% / -0.66%p — reaches +20% more often (40% vs 26-28% base) but loses more; the Dec-2026 winners' profile does not generalize.

## 2026-12-22 — 미너비니 돌파 + 사장님 가설 넣고 빼기 (pre-registered, exploratory)
Owner: "여기서 내 가설을 뭘 넣고 빼고를 너가 확률적으로 계산해서 더 수익률이 좋아지는 거를 찾아보면 되겠네".
Start TT_BO. ADD: W21 (5w>20w, crossed within 4 weeks), EARN, LEADER, THEME (peers8 > 0), GIVEBACK (rise >= 30%, >= 30% of it given back),
VOL3 (turnover >= 3x), QUIET (peak 3+ weeks old). REMOVE: noRS, noHIGH, noVOL, noSTACK.
Selection on 2020-22 only: greedy <= 3 steps, best mean excess with n >= 300, kept only if +0.2%p. Frozen rule tested once on 2022-26.
Pass: net > 0 and excess > 0 both periods, 2022-26 p < 0.01, 2022-26 excess above TT_BO's. Singles in 2022-26: reading only.
Module: research/exploratory_owner_mix.py.
Result (2026-12-22, run 50939004745, re-run after a transient D1 401): frozen = TT_BO + W21 (step 1 W21 +1.20%p excess; step 2 best noHIGH +1.04%p < +0.2%p gain, not kept).
- TT_BO+W21: 2020-22 n 371, +1.72% / +1.20%p (p .084); 2022-26 n 501, +1.00% / +1.26%p (p .063), hit20 42%; beats TT_BO's 2022-26 excess (+0.91%p).
- 연구 기준 (p < .01): FAIL. 사장님 기준 (p <= .019): FAIL — only the luck check fails (small n).
- Singles, 2020-22 | 2022-26 excess (2022-26 reading only): EARN +0.20 | +1.29; LEADER -0.38 | +1.27; THEME +0.38 | +1.83; GIVEBACK +0.01 | +0.58;
  VOL3 -0.16 | +1.51; QUIET -0.12 | +0.66; noRS +0.25 | +0.88; noHIGH +0.10 | +0.94; noVOL +0.06 | +1.17; noSTACK +0.05 | +0.94.

## 2026-12-22 — 사장님 판정 기준 (owner standard, set AFTER seeing results)
Owner, asked about raising the chance-of-luck limit to 3%: "그래 1.5에서 1.9프로로 고정". Read as: owner standard p <= 0.019 (1.9%).
Two labels from now on: 연구 기준 (pre-registered alpha, unchanged) and 사장님 기준 (p <= 0.019, set after the known-algorithm results).
- exploratory_known_algos TT_BO (2022-26 p .019, both periods net and excess > 0): 연구 기준 미통과 / 사장님 기준 통과 (사후).
Caveat recorded: with 5 rules tested, a per-rule limit near 2% lets about 1 in 10 such batches pass one rule by luck; 2020-22 alone p .36.

2026-12-22: owner named TT_BO + W21 "HW520" ("HW520으로 하자"). Forward-log rule hw520 (subset of minervini_breakout) from the week of 2026-12-25; definition unchanged.

## 2026-12-22 — 사장님 골든크로스 "탁 뚫을 때" (pre-registered, exploratory)
Owner: "이런것들은 이미 골든크로스가 지나간도아냐? 내기준은 5호선이 10, 20, 120 이런 거 이렇게 탁 뚫을 때를 얘기하는 건데".
Rules: XA = the week 5w goes from <= to > max(10w, 20w, 120w); XB = same incl. 60w; XA_BO = XA + 6-week-high breakout on >= 1.5x turnover;
XA_UP = XA + 40w rising. Same sample/exits/price rule as known_algos; 120 weeks of history needed (signals from ~mid-2021).
Pass 연구 기준: net > 0 and excess > 0 both periods, 2022-26 p < 0.0125. 사장님 기준: same with p <= 0.019.
Module: research/exploratory_hw_cross.py.
Result (2026-12-22, run 50944858989): ALL 4 FAIL both standards. Net / excess, 2020-22 (signals 2021-22 only) | 2022-26:
- XA n 1,640 | 3,989: -2.83% / -0.43%p | -0.57% / +0.38%p (p .074). XB: -2.76% / -0.30%p | -0.34% / +0.50%p (p .046).
- XA_BO n 459 | 1,121: -1.96% / +0.49%p | +0.37% / +1.08%p (p .016, hit20 37%) — fails on 2020-22 net < 0 (that window's base -2.3%).
- XA_UP: -2.91% | -0.51%. The exact cross week is weaker than HW520 (TT_BO + 5w/20w cross within 4 weeks: +1.72% | +1.00%).
2026-12-22: owner "응 비교용으로 기록에 넣어줘" — forward-log rule hw_cross_bo = exploratory_hw_cross XA_BO, unchanged, from the week of 2026-12-25 (comparison with HW520; failed both standards). forward_log now loads 130 weeks.

## 2026-12-22 — HW520 하락 폭 (descriptive, no pass/fail)
Owner: "응 HW520 떨어질때 얼마나 떨어지는지 재봐". Module research/exploratory_hw520_downside.py: per group (all, W21, XA_BO, TT_BO, HW520),
loss rate, stop rate, mean loss, net 10/5/1% worst, worst trade, deepest low while held, and share of weekly stops that later reached +20%.
Same sample/exits/price rule.
Result (2026-12-22, run 50954318467), 2022-26 (2020-22 similar): HW520 n 512 — net +1.0%, hit20 42%, loss rate 54%, mean loss -14.8%
(all -12.2%), weekly-stop rate 47% (all 40%), mean stop exit -16.0%, net <= -15% in 21% (all 16%), <= -25% in 4.3% (all 1.6%), worst -67.2%,
deepest low while held median -13.1% (all -11.0%); only 11% of stopped trades later reached +20% (all 6%). TT_BO similar; W21 alone
net -1.2%, stop 43%. Reading: HW520 swings wider both ways (bigger, more frequent wins and deeper losses); the stop is rarely wrong.
2026-12-22: owner "hw520은 내가널 만들기시작한날부터해" — research/hw520_backfill.py re-runs HW520 on weeks 2026-12-11 and 2026-12-18 as a separate 소급 기록 (named after those weeks), not merged into the official log/scorecard.

## 2026-12-22 — 승률 60% 찾기 (pre-registered, exploratory; research only, house exits unchanged)
Owner: "승리할 확률이 60-70프로는 되야 너가 추천하는걸 믿고 내가투자할수있지", then "웅 시험해".
Exit grid on the same entries: target +5/7/10/15/20%, weekly-close stop -5/7/10/15% or none (next open), hold 10/20/30 sessions; win = net > 0.
Groups HW520, TT_BO, W21. Choose on 2020-22 only: among combos with win >= 60% (n >= 100), highest mean net; test once on 2022-26.
PASS: win >= 60% and mean net > 0 both periods; 2022-26 block-bootstrap P(mean <= 0) < 0.0167 (연구 기준) / <= 0.019 (사장님 기준).
Module research/exploratory_win60.py.
Result (2026-12-22, run 50963826840): ALL 3 FAIL both standards (win >= 60% held, mean net did not).
- HW520 chose +7% / -15% / 30: 2020-22 win 72%, net +1.3%; 2022-26 win 69%, net -0.2% (p .61). House +20/-10/30: net +1.5% | +0.6%, win 47% | 45%.
- TT_BO chose +10% / -15% / 30: win 63% | 64%, net +0.8% | +0.2% (p .29). W21 chose +7% / none / 30: win 65% | 64%, net +0.1% | -1.1%.
- Win 70-80% is reachable (+5% target, wide or no stop) but mean net ~0: average gain +6%, average loss -16..-23%, worst -80%+.
- Days to +20% (house exits, hits only): HW520 median 6 sessions, ~46% within 5 sessions, ~8% in sessions 21-30.
2026-12-22: owner "응" — forward_mark.exit_compare reports, for hw520 and minervini_breakout entries, house exits (+20/-10/30) vs +5/-15/30 side by side. Comparison only; house exits unchanged.

## 2026-12-22 — 크게 오른 다음 날 눌림 매수 (pre-registered, exploratory)
Owner: "확상승 하고 거리라인이 좀 있으면서 살짝 그 다음날 좀 떨어지고 있으면 그때 들어가는 방식", 거리라인 = "2" (거래량 터짐).
Event day: close >= +8% vs previous close, turnover >= 3x prior 20-session average, prior average >= 30억, common share, price rule; one per stock per 20 sessions.
Cohorts ALL and TREND (close > 150d avg, 150d avg rising over 20 sessions, 50d > 150d). Entries: OPEN (next open) vs DIP_k limit buy at
close x (1-k), k = 2/3/5%, within 3 sessions (missed = cash 0%). House exits from the fill day. PASS per cohort and k: per-signal mean
above OPEN in both periods and 2022-26 paired block p < 0.0167 (연구 기준) / <= 0.019 (사장님 기준). Module research/exploratory_dip_entry.py.
Result (2026-12-22, run 50989215988): ALL 6 FAIL both standards. Events 4,454 | 6,569 (TREND 2,767 | 3,396).
- OPEN: ALL -0.28% | -1.16%, TREND -0.20% | -0.49% (hit20 34-38%).
- DIP per signal: ALL dip2 +0.27% | -0.93% (p .058), dip3 +0.27% | -0.89%, dip5 0.00% | -0.76%; TREND dip2 +0.48% | -0.52%, dip3 +0.53% | -0.66%, dip5 -0.13% | -0.94%.
  2020-22 better than OPEN, 2022-26 TREND worse; per filled trade no better.
- Signals that never dipped (missed) were the strongest: their OPEN result +5..+10%, hit20 47-64% vs ~35% overall.

## 2026-12-25 — 더 좋은 법칙 찾기 (pre-registered, exploratory)
Owner: "생각없이 답하지말고 더좋은가설과 법칙을찾아봐 성공해야해". Written before any run. Module research/exploratory_next_rule.py (exact definitions in its docstring).
Judged 4: CG = calm trend + owner's golden cross week (noticed after the fact on 2026-12-20, so robustness only); HWC = HW520 + 60-session volatility <= 3.07%;
MBC = Minervini breakout + the same calm cut; RANK = weekly top 5 of a walk-forward model (ridge + boosted trees, past data only, refit half-yearly, 49-day purge).
Pass: signs in both periods as in the docstring, 2022-26 excess above the plain parent, and 2022-26 p < 0.0125 (연구 기준) / <= 0.019 (사장님 기준).
Stricter luck check than before: 8-week blocks, because trades overlap for up to 6 weeks. House exits and owner price rule unchanged. A pass only earns a forward-log rule.
Result (2026-12-25, run 51802474234): CG passes both standards; HWC, MBC, RANK FAIL. Net / excess, 2020-22 | 2022-26 (p = 8-week blocks):
- CG n 1,491 | 1,676: +0.94% / +1.10%p | +1.19% / +1.50%p (p .0005); win 46%, hit20 23%, mean loss -9.1% (HW520 -14.8%); parent C +0.99%p. Excess > 0 every year 2020-26 except 2022H1;
  net < 0 in 2022 and 2024. NOT fresh proof (noticed after the fact 2026-12-20). 10-slot account, RS order, 2022-26: x0.98, beats 76% of random accounts only.
- HWC n 85 | 65: +1.22% / +1.92%p | +1.36% / +1.61%p (p .26), too few. MBC: +1.62% / +2.22%p | +0.17% / +0.47%p (p .30), below TT_BO. RANK: 2022-26 +0.25% / +0.64%p (p .17).
- With the stricter 8-week check, TT_BO's 2022-26 p moves from .019 to .074 (it would no longer meet the owner standard) and HW520's from .064 to .102.
- CG added to the forward log as calm_cross (definition unchanged) from the week ending 2026-12-25.

## 2026-12-25 — 실제로 살 수 있나 (descriptive, registered before the run)
Friday's prices usually reach us on Monday, so a weekly signal is often seen after the Monday open that every study uses as the entry price. Module research/exploratory_practical.py:
entry one session later, and the spread of 10-slot accounts over 500 random buying orders of the rule's own signals. For C, CG, HW520, TT_BO. No pass/fail; no rule is chosen from it.
Result (2026-12-25, run 51804333947), 2022-26 (2020-22 in the json). Net at the Monday open -> one session later; 10-slot account over 500 own-signal orders, median (5th-95th), on time -> late:
- CG +1.19% -> +1.19% (late excess +1.39%p, p .001); account x1.28 (0.93-1.64) -> x1.34 (0.99-1.81); at 1.0% cost x1.08; random stocks x0.87. The x0.98 above came from taking high-RS signals first.
- HW520 +1.00% -> +0.17% (late excess +0.09%p, p .47); account x1.10 -> x0.79, 0 of 500 orders above 1 when late. Same direction in 2020-22 (x1.35 -> x1.07).
- TT_BO +0.54% -> -0.01%; account x0.51 -> x0.35. C +0.92% -> +0.89%; account x1.21 -> x1.19.
Reading: HW520's edge depends on buying at the first open after the signal; CG's does not. Descriptive, exposed periods, booked equity only.

## 2026-12-26 — 신규 상장주 (descriptive, registered before the run)
Owner: "신규주인데 이걸로돈은많이잃었엇어 하면안되는게맞긴해", then "하지만 큰돈을벌수있어 100%이상갈때도있지 물론그반대도되고". Module research/exploratory_new_listing.py:
buying new listings at the day-1 close, or the open of day 2 / 6 / 21 / 61; house exits and plain 20/60-session holds; how often the price doubles or halves. No pass/fail, no rule chosen.
Follow-up "어떤건 가고 안가고는 어껗게 알까?" added before the run: split by holding the day-1 close, and a first new high after 20+ sessions on 1.5x turnover.
Result (2026-12-26, run 51924159380; read 2022-08..2026-08 first, 417 listings, 400 measured). House exits net mean / win, then share reaching 2x / falling to half within 60 sessions:
- day-1 close -3.8% / 41%, 10% / 32%; day-2 open -6.7% / 32%, 10% / 33%; day-6 -6.6% / 29%, 5% / 20%; day-21 -3.0% / 35%, 7% / 9%; day-61 -1.0% / 40%, 8% / 8%.
- 60-session hold from the day-2 open: mean -19.8%, median -29.6%; 1.5% ended at +100% or more, 50% ended at -30% or worse.
- Holding the day-1 close does not separate winners: day 6 -4.0% (strong) vs -7.9% (weak); day 21 -2.5% vs -3.2%; all negative.
- New high after 20+ sessions on 1.5x turnover: +1.1%, win 45%, n 73 (2019-22 +4.6%, win 55%, n 76). Not significance-tested, n small: a lead only.
CAUTION: 2019-22 is contaminated. Its names include old companies whose long trading halt ended (e.g. 경남제약, 피앤텔, UCI), which the filter reads as new listings; do not quote that window as clean.
2022-26 can hold a few such cases too (halts longer than about 14 months). No price rule or liquidity filter was applied.

## 2026-12-26 — 목표 15%로 낮추면 (descriptive, registered before the run)
Owner: "그럼 15프로로 낮출까? 한종목 그럼성공률이높아질까?". Module research/exploratory_target.py: targets 10/15/20/30% on the same entries, stop and
holding time, for CG, C, HW520, TT_BO, both periods; per trade and as a 10-slot account. No pass/fail. House exits unchanged unless the owner decides.

## 2026-12-26 — 한 종목씩 갈아타기 (descriptive, registered before the run)
Owner: sell at 15-20% and move straight to the next recommendation, "나는 한 종목만 살 거거든". Module research/exploratory_rotation.py: 2,000 random
histories holding 1 / 2 / 3 / 5 stocks at a time, targets 15 and 20%, for CG, HW520, TT_BO and any stock. Choice among signals is random. No pass/fail.

## 2026-12-26 — 모든 규칙을 한 종목 계좌로 다시 (pre-registered, exploratory; written before any result)
Owner: "여태까지 시험하고 평가했던 모든 것들이 다시 다 뒤집어서 한 종목으로 다시 시작해봐", compounding, and "6천만 원 넣고 4천만 원은 이제 물탈 준비를
하거나". Module research/exploratory_one_stock.py; rules, money plans and the PASS rule are in its docstring (16 rules judged, research p < .05/16 = .003,
owner p <= .019). House exits unchanged. NOT covered: rules needing earnings, themes, news, sector leaders or minute data, and RANK.
The one-off scaling test of 2026-12-14 (add at -5%, one pattern) already found averaging down no better; this repeats it at 60/40 for every rule.
Results 2026-12-26 (all 2020-22 | 2022-26):
- Target check (run 51945159987), CG 10-slot median: +10% 1.19 | 1.21, +15% 1.24 | 1.27, +20% 1.21 | 1.28, +30% 1.25 | 1.20. HW520 at +15%: 1.49 | 0.88 (+20%: 1.33 | 1.09).
- Rotation (run 51945682776), one stock, +20%, median final: CG 0.99 | 1.07 (5-95%: 0.33-3.47, below start 46%), HW520 0.80 | 0.15, TT_BO 0.95 | 0.18, any stock 1.00 | 0.43. CG with 5 stocks 1.27 | 1.19, below start 13% | 25%, fall 31% | 26%.
- One-stock retest (run 51946591995): 0 of 16 rules PASS. No rule keeps losing histories at <= 25% in either window. Only C has a median above 1 and above ALL in both windows
  (1.11 | 1.09; below start 42% | 44%). CG 0.99 | 0.96 (differs from the rotation run only by same-morning reinvestment and random picks: read it as about flat).
  HW520 0.89 | 0.10, TT_BO 0.85 | 0.08, W21 0.94 | 0.41, REBREAK 0.63 | 0.75, BOTTOM 0.91 | 0.23. Per-trade luck check still passes for C, QPC, CG (p .0002).
- Money plans, 2022-26 median (5% worst): CG full 0.96 (0.31), p60 1.07 (0.53), add_stop 1.15 (0.46), add_nostop 1.17 (0.44); C 1.09 (0.32), 1.14 (0.55), 1.11 (0.40), 1.37 (0.47).
  2020-22: CG 0.99, 1.04, 1.00, 1.03; C 1.11, 1.11, 1.11, 1.12. Putting in less helps mainly by losing less; averaging down adds little over leaving the 40% in cash.
  add_nostop had single trades down to -67% (CG) and -86% (C) of the whole account.

## 2026-12-28 — 장중 알림: 조회순위 + 거래량 (forward record only, frozen before any record)
Owner: Kiwoom real-time inquiry ranking plus a volume burst, "우리가, 뽑아놓은 순위중에 이런거에 포착되면 나에게 알려줄수있어?" Program live/w21_alert.py (read-only, on the
owner's computer); definitions in its docstring. No history of the ranking exists, so there is no backtest. Read only after 100 ALERT events:
useful if the mean net return (0.5% cost) at +30 min or the close is > 0 AND above RANK, BURST and CONTROL. Until then unverified.

## 2026-12-28 — 이미 많이 오른 종목 빼기 (pre-registered, not extended)
Owner: "사실 많이오른자리이긴함", "점점 좁혀갈수있다는 희망이보이는데?". Parents G and CG; cuts W10, M20, E15; definitions and pass rule in
research/exploratory_not_extended.py, fixed before any run.
Result (2026-12-28, run 52267957869): ALL 6 FAIL. No rule change.
- G (2020-22 / 2022-26 mean net): parent +0.31% / -0.72%; W10 kept +0.37% / -0.64%; M20 kept +0.63% / -0.46%; E15 kept +0.48% / -0.54%. Kept > dropped in
  both windows for all three cuts, but every kept mean is negative in 2022-26 (diff p .34 / .15 / .22).
- CG: parent +0.94% / +1.19%; W10 kept +0.90% / +1.28%, M20 +0.94% / +1.11%, E15 +0.69% / +1.23%; no cut is better in both windows (diff p .25 / .67 / .41).
- Already-risen G stocks (M20 dropped) reach +20% more often (33% / 34% vs 25% / 25%) but lose more when wrong (-12.7% / -14.3% vs -10.2% / -11.2%).
- One-stock account median (shown only): G .86 / .46 -> M20 .99 / .69; CG .99 / .96 -> M20 .99 / .92.

## 2026-12-29 — 파는 방법: 손절선 올리기 (PRE-REGISTERED, written before the run)
Owner: "20% 넘었는데도 불구하고 이거를 더 홀드하냐 안 하냐 항상 이런 딜레마", "항상 가게되면 더 가게되더라고", "파는방법시험 고고". Module
research/exploratory_exit_lines.py; the four policies, fills and the PASS rule are in its docstring (8 judged: 4 policies x CG and G; research p < .05/8,
owner p <= .019; both windows must beat the house exit per trade and in the one-stock account median). HW520 and ALL are shown only.
Related earlier result: half / full trailing after +20% on uptrend_rebreak changed the mean by 0.1-0.2%p (2026-12-13). The house exit changes only by owner decision.
Result (2026-12-29, run 52441928286): **all 8 FAIL; the house exit stays.** House path matched the shared simulation on every trade. Mean difference against house, 2020-22 | 2022-26 (p for 2022-26):
- CG (n 1,491 | 1,676; house +0.94% | +1.19%, account median 0.99 | 0.96): be10 -0.39 | -0.26%p (.97); be10_trail -0.39 | +0.05 (.43); ride20 +0.25 | +0.30 (.079), account 0.97 | 0.97; half20 +0.13 | +0.15 (.079), account 0.94 | 1.00.
- G (n 3,879 | 5,546; house +0.28% | -0.76%, account 0.88 | 0.38): be10 -0.24 | -0.01; be10_trail -0.30 | +0.13 (.27); ride20 -0.07 | -0.09; half20 -0.04 | -0.04. No account median above house in both windows.
- Of the trades that touched +20%, riding ended better than selling in about 40-43% (CG) and 36% (G). A 10% trail beats +20% only after a high above about +33%.
- The entry-price stop lowers the win rate (CG 45% -> 37%, 47% -> 39%) and the mean loss (-9.4% -> -7.4%), but sells about as many later winners as it saves losers.
- Shown only: HW520 one-stock account 2022-26 stays 0.05-0.09 under every policy; the 2020-22 gain of be10 (0.85 -> 1.30) does not repeat.

## 2026-12-29 — 미국 주식에서 가설만 시험 (PRE-REGISTERED, written before any US price was read)
Owner: "이런것을 미국주식에도 대입가능해? 너가? 추천가능해?" then "가설만해봐". Module research/us_hypothesis.py: frozen Korean rules CG, G, HW520 on US common shares,
2014-2019 and 2020-2026; sample, windows, PASS rule and limits are in its docstring (3 judged; research p < .05/3, owner p <= .019, both windows positive).
First market this project has never looked at, so a pass or a fail weighs more than another Korean re-test. No US recommendation follows from it.
Free data, personal use: raw prices stay outside the repository; only the result summary is published.

## 2026-12-29 — 급등주 종가베팅 (PRE-REGISTERED, written before the run)
Owner: "내일 10%또 오를거같아서", "종가베팅이구나 그게", "웅". Module research/exploratory_close_bet.py: buy the close of a day that rose 20-30%, sell next session at the
open / close / +10% target. Definitions, the three judged cells and the PASS rule are in its docstring (research p < .05/3, owner p <= .019, both windows > 0).
Upper-limit closes are shown apart because they can hardly be bought. The general close bet (2026-12-22) already failed.
Result (2026-12-29, run 52485749346): **all 3 judged cells FAIL** (FREE, n 1,105 | 2,693). Mean net 2020-22 | 2022-26: open -0.62% | -0.29%, close -1.48% | -0.89%, +10% target -0.36% | +0.06%.
- Next session's high reached +10% in 31% | 28%, the close was +10% or more in 9% | 9%, the low reached -10% in 21% | 16%. New listings (n 23 | 94) also negative at the open; +10% target +0.7% in 2022-26, not significant.
- The 25-30% risers were worse than the 20-25% ones. One 2022-26 trade shows +271%, a price-basis break that flatters the FREE and 20-25% means slightly.
- Shown only: closes at the upper limit gained +5.2% | +5.1% at the next open (win 74% | 72%), but a limit close has a queue of unfilled buyers, so this is not a tradable result; buying during the day and missing the limit lands in FREE.

## 2026-12-29 — 후보 중 1등 뽑기 (PRE-REGISTERED, written before the run)
Owner: "나는 한 종목만 살 거거든", "다음, 1등 뽑기 시험 시작해". Module research/exploratory_pick_one.py: seven fixed rankings inside each week's golden cross (G) and calm golden
cross (CG) signals against a random pick of the same week. Definitions, PASS (14 judged; research p < .05/14, owner p <= .019) and USABLE (one-stock account above
its start in both windows) are in its docstring. Different from RANK (2026-12-25), which ranked the whole market with a fitted model and failed.

## 2026-12-29 — 1~3월에 두세 배 가는 종목 (DESCRIPTIVE, definitions written before the run)
Owner: "11월이나 12월에 찾아야 돼 ... 1월부터 3월까지 ... 200-300% 그런 종목도 한번 유심히 찾아봐" (example 한라캐스트). Module research/exploratory_big_winners.py. Counts per quarter how many
stocks doubled or tripled at their best, whether January-March is special, and which traits visible the day before the quarter were more common, always next to the losses of the
same group. No pass/fail: any trait that looks useful must be registered as its own rule and tested before use.

Result (2026-12-29, pick one, run 52523230048): 14 judged, ALL FAIL both standards. First pick's skill over the same week's pool (%p), 2020-22 | 2022-26 (p):
G: CALM +0.99 | +1.22 (.060, nearest); STRONG -0.98 | -0.55; VOLUME +2.59 | -1.73 (reversed); NOTRUN -0.02 | -0.17; POP -5.15 | -0.11; EARN +0.34 | +0.30 (.23); OWNER -0.45 | +0.16.
CG: CALM +0.39 | +0.05; STRONG -0.32 | +0.30; VOLUME +0.75 | +0.23 (.40); NOTRUN -0.81 | +0.01; POP +1.83 | -1.04; EARN -0.68 | +0.62 (.14); OWNER +0.02 | +0.84 (.15).
One-stock account: no ranking above its start in both windows with a pass. No ranking is adopted.

Result (2026-12-29, big winners, run 52523896210), descriptive. Share of stocks at least doubling at their best inside a quarter: 2019-22 3.2%, 2022-26 3.7% (tripling 0.6% each).
By quarter Q1/Q2/Q3/Q4: 2.2/4.4/3.5/2.6 | 6.0/5.3/1.9/2.1, so January-March is not special in both windows. Same direction in both (Q1): high over the 120-session low (3.6 v 0.9 | 10.5 v 4.2)
and high volatility (3.9 v 1.0 | 10.6 v 1.3), but the same groups' median end was worse (-13.6 v -4.8 | -3.3 v +0.7; -16.2 v -1.3 | -3.0 v +0.6).
OWNER shape Q1: 4.0% of 101 | 6.0% of 201 (all: 2.2 | 6.0), median end -9.2 | -7.2. HALLA traits Q1: 4.5% of 22 | 14.3% of 56, median end -13.3 | -8.1. Nothing is adopted.

## 2026-12-29 — 테마가 돌아오는 간격 (DESCRIPTIVE)
research/theme_returns.py on 25 consecutive sessions of the owner's theme tables (2026-11-24..12-29; 14 of them received 2026-12-29). Rising themes listed again after dropping off: within 5 sessions 54% (33/61),
10: 67%, 15: 77%; the same days in random order give 56 / 79 / 90%, so no timing beyond how often a theme is listed. Stocks first listed 15+ sessions ago (205): 29% listed again 5-15 sessions later, 55% never again within 15.
One month, one author's choice, "listed again" is not a return on money. No rule adopted.

Update (2026-12-29, 33 sessions 2026-11-12..12-29 after 8 more tables): themes back within 5/10/15 sessions 52/65/76% (random order 53/74/86%); stocks first listed 15+ sessions ago (323): 25% listed again
5-15 sessions later, 60% never within 15. Same reading: no timing effect.
Watch list fixed before its outcome is known (theme off the owner's tables for 5+ sessions counting the stock itself, golden cross in the week of 2026-12-25, latest quarter improving, owner's price rule, 20-day turnover >= 3bn won):
한국콜마, 파이버프로, 엘티씨, 솔트룩스, 오이솔루션. Closes 2026-12-28: 124,300 / 12,090 / 39,850 / 16,450 / 28,500. Comparison group: the other golden crosses of that week in the forward log. Not a rule.
Update (2026-12-29, 36 sessions 2026-11-09..12-29): themes back within 5/10/15 sessions 52/68/80% (random order 55/75/86%); of 343 stocks first listed 15+ sessions ago 29% again 5-15 sessions later, 59% never within 15.
Update (2026-12-30, 37 sessions): themes back within 5/10/15 sessions 52/69/81% (random order 55/76/86%). Entertainment came back after 28 sessions off, inter-Korean after 16. Watch only from here, noted after its 2026-12-30 rise: JYP Ent. (in the log since 2026-12-18 as quiet_after_rise).

## 2027-01-01 — 이익 따라잡기 (PRE-REGISTERED, written before the run)
Owner: "너가 제시할수있어? 새로운 이론을 만들기". A researcher's theory, kept apart from the owner's hypothesis, which is unchanged. Module research/exploratory_profit_gap.py:
the last four quarters' operating profit is up 20% or more, the 52-week price change is at most half of that, the market cap is at most 10 times that profit, and the latest quarter is
still above a year before. Judged 3: alone, with the owner's golden cross, with the calm trend. PASS and USABLE (one-stock account) are in its docstring. No earlier study compared profit with price.
Result (run 53155852829): ALL 3 FAIL. Net / excess, 2020-22 | 2022-26 (8-week-block p of 2022-26); profit history unknown for 20% | 17% of rows:
- GAP n 3,821 | 5,643: +0.04% / +0.52%p | -0.56% / +0.34%p (p .21), below its parent VALID (+0.42%p). GAP_C n 1,595 | 2,160: -0.69% / +0.82%p | -0.41% / -0.04%p (p .55).
- GAP_G n 174 | 315: +1.06% / +0.97%p | +0.15% / +1.34%p (p .035): signs right and above the plain golden cross (+0.16%p), but misses both luck standards. One stock, random choice:
  median 1.02 | 0.92, below start 49% | 56%; largest gap first 0.82 | 1.34. Not usable. No forward-log rule; no cut is retuned on these periods.
Owner, after seeing the failure: "응 비교용으로 기록에 넣어줘" (2027-01-01). GAP_G goes into the forward log unchanged as profit_gap_cross from the week ending 2027-01-01 (first entry at the open of
2027-01-04, unknown when added). Comparison only: not in SHOWN, never a candidate, judged with the other rules after 30 closed trades. The live log uses raw prices, so a stock whose close broke the
daily limit within a year (split, merger, long halt) is skipped; this guard is the only difference from the test.

## 2027-01-02 — 새 이론 세 가지 (PRE-REGISTERED, written before the run)
Owner: "다른 새로운 이론도 만들어서 시험해봐". Researcher's theories, kept apart from the owner's hypothesis. Module research/exploratory_three_ideas.py: REACT (a good quarterly report that the
market answered with price and turnover), ACCUM (money on rising days while the price stays flat), SHRINK (fewer listed shares than half a year ago). Each alone and with the owner's golden cross:
6 judged, research p < .05/6, owner p <= .019. Definitions, PASS and USABLE are in its docstring. None of the three was tested before.
First run 53252220960: BUG, SHRINK had 0 signals in 2020-22 because unseen_test.window_loader drops listed_shares after the price adjustment, so that window was never tested for it. 2022-26 was seen
(SHRINK n 6,056, +1.13% / +1.81%p, p .0002; SHRINK_G n 322, +1.11% / +1.97%p, p .018). The share counts are now saved before the drop; no definition, threshold or pass rule changed. Written before the re-run.
Result (run 53253105219; the other groups are identical to the first run). Net / excess, 2020-22 | 2022-26, p = 8-week blocks in 2022-26:
- SHRINK n 684 | 6,056: +0.47% / +0.44%p | +1.13% / +1.81%p (p .0002): PASSES both standards, NOT usable (one stock, random choice: median 1.86 | 1.00, below start 13% | 50%). Excess > 0 every year except 2022H1.
  Weak spots: 2020-22 alone is not significant (p .27), net < 0 in 2026 (-1.3%, excess +1.0%p), worst trade -69%, and the fall may come from spin-offs or mergers, not only cancelled treasury shares.
- SHRINK_G n 32 | 322: -0.55% / +0.15%p | +1.11% / +1.97%p (p .018): too few in 2020-22, no verdict. REACT +2.67% / +0.11%p | -0.57% / +0.22%p (p .40) FAIL; REACT_G n 74 | 79 too few.
- ACCUM -0.51% / -0.56%p | -1.40% / -0.60%p FAIL (worse than average in both windows); ACCUM_G +0.51% / -0.03%p | -1.00% / +0.18%p FAIL.
As registered, SHRINK enters the forward log as share_shrink from the week ending 2027-01-01 (first entry 2027-01-04 open). Not shown as a candidate until it has its own forward record.

## 2027-01-02 — 전부 섞어 보기 (PRE-REGISTERED, written before the run)
Owner: "새로운 이론이랑 해서 경우의 수 둔 다음에 한번 시험해봐. 여러 가지를 섞어서 해봐야지 무엇이 맞는지 모르잖아". Module research/exploratory_all_mix.py: all 1,470 combinations of 1-4 out of 14 conditions
(9 owner's, calm trend, 4 researcher's). Chosen on 2020-04..2024-07, top 5 frozen, confirmed once on 2024-08..2026-11; then the luck of the best of all combinations, and whether the past ranking
predicts the later one. CHOOSE, CONFIRM, luck_all and USABLE are in its docstring. Known beforehand: GOLD+CALM and SHRINK already looked good on all of these years, so the confirming period is not fresh for them.
Result (2027-01-02, run 53289347004, 176,537 stock-weeks, 1,470 combinations, 180 eligible): NONE USABLE for a one-stock owner. Confirm period 2024-08..2026-11, net / excess:
- RECENT+THEME+QUIET+GAP: n 51, +1.18% / +4.04%p, p .0117, luck_all .001: owner standard PASS, research FAIL (.01). One-stock median 1.34 (choosing) | 1.04 (confirm), 47% of histories below the start.
- QUIET+CALM: n 6,534, +2.58% / +1.22%p, p .0022, luck_all .001: both standards PASS. One-stock median 0.91 | 1.20, 54% | 36% below the start.
- GOLD+EARN+THEME+CALM: n 136, +2.71% / +1.83%p, p .0635: FAIL. One-stock median 1.46 | 1.82, 24% | 2% below the start (best account, but the rule did not pass, and picking it by account is after the fact).
- RECENT+EARN+QUIET+CALM p .35 FAIL; GOLD+QUIET+CALM p .12 FAIL.
- Search skill: rank correlation .28 over 723 combinations. Of the 10 highest-net combinations of the choosing period, 8 lost money afterwards. 57% of all combinations were above zero net afterwards.
- CALM alone: luck_all .004; nine of the ten best in hindsight contain CALM. GOLD, RECENT, VOL, THEME, LEAD, SETTLE, QUIET alone: luck_all 1.0.
- Caveat: GOLD+CALM, CALM and SHRINK had been seen on these years before, so this is not fresh evidence. No rule or recommendation changes.
2027-01-02: owner "웅" to logging two combinations for comparison, not as recommendations. Forward-log rules mix_recent_theme_gap (RECENT+THEME+QUIET+GAP) and mix_cross_earn_theme_calm
(GOLD+EARN+THEME+CALM), definitions unchanged, from the week ending 2027-01-01 (first entries at the open of 2027-01-04). Differences from the study: raw prices (the gap rule skips stocks with a price break
within a year) and a peer-group refresh counted from the first loaded week. Neither is shown as a candidate.

## 2027-01-02 — What rose after the 2026 Iran war outbreaks (DESCRIPTIVE, no pass/fail; run 53309057705)
Owner asked which stocks rose last time. research/war_check.py, last close before the news -> after. 2026-02-28 outbreak: median liquid stock -13% in 5 sessions, -12% in 20. Oil distributors opened +30% (limit),
+49% at 5 sessions, but -13% at 20 sessions measured from the first open; defence +21% at 5, -10% from the open at 20. July clash (from 07-07 and 07-10 closes): defence fell (-9% / -8% at 5), refiners +1% / +11% at 5,
+5% / +21% at 20. The 30 biggest first-outbreak winners did no better than the market's fall the second time (-5% / -8% at 5). Only 흥구석유 among the oil distributors rose clearly every time. Three overlapping events: no rule.
