"""PRE-REGISTERED (VALIDATION_PROTOCOL 2026-12-18): same as exploratory_owner_earn, but the owner clarified "그러니까 내
말은 골든 크로스를 얘기하는 거야": week i = the golden cross week, where the 5-week line rises above both the 10- and
20-week lines (it was not above the higher of them the week before), still under the 60-week line (his earlier
"초록도 뚫으러 가잖아"). Bottom, volume and earnings conditions, entry, exits and pass rule unchanged."""
from . import exploratory_owner_earn as e
e.MODE="cross";e.OUT="research/status/exploratory_owner_gc_adjusted.json"
if __name__=="__main__":e.main()
