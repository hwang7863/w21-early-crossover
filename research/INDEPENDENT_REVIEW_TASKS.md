# Independent review tasks — pending, not performed

Use separate fresh reviewer contexts against the same pinned commit and input snapshot. Do not share preliminary findings between A/B/C until all reports are submitted. No paid resources, production changes, secrets, or holdout access.

A: reconcile raw and packed KRX snapshots, exact row counts, duplicates, trading-calendar gaps, corporate actions and point-in-time membership. Report evidence and missing data separately.

B: independently implement weekly OHLC, SMA5/20/21, bottom reversal and next-session returns using standard library arithmetic; compare outputs only after implementation. Test missing weeks, ties, exact threshold, costs and ambiguous daily bars.

C: independently verify sector return ranks, revival three/four weeks ago, peer ranks and receipt-specific financial availability. Seek counterexamples and survivorship/lookahead bias. Distinguish sector from theme.

D: reconcile A/B/C results by fixture and code version. Require reproducible commands, output logs, sample size, disagreement and disposition. Do not sign off absent independent reviews or actual data. Prioritize bottom, earnings turnaround and sector revival, retaining baseline and negative controls.

Report template: reviewer identity/context; commit; input hash; commands; observed output; expected output; discrepancies; severity; limitations; decision (pass/fail/blocked). No fabricated results. All four reviews currently pending.
