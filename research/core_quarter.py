"""Convert explicitly identified cumulative amounts; never certify historical availability."""
from decimal import Decimal, InvalidOperation

def amount(value):
    try:
        n=Decimal(str(value).replace(",","").strip())
        return n if n.is_finite() else None
    except (InvalidOperation,ValueError):
        return None

def standalone(current, previous=None):
    """Inputs must carry independently established period basis and version compatibility."""
    q=current.get("quarter")
    if q not in (1,2,3,4): return None
    n=amount(current.get("amount"))
    if n is None: return None
    basis=current.get("period_basis")
    if basis=="standalone_quarter" or (basis=="cumulative" and q==1): return n
    if basis!="cumulative" or previous is None: return None
    keys=("corp_code","year","scope","currency","account","version_group")
    if any(not current.get(k) or current.get(k)!=previous.get(k) for k in keys): return None
    if previous.get("quarter")!=q-1 or previous.get("period_basis")!="cumulative": return None
    p=amount(previous.get("amount"))
    return None if p is None else n-p
