"""Experimental lossless JSON table encoding for KRX snapshots.
Not used by production collector until real snapshots and cross-language readers pass.
Preserves every key, missing vs null, and JSON value. No numeric rounding.
"""
import gzip,json

def compact(rows):
    if not isinstance(rows,list) or any(not isinstance(x,dict) for x in rows):
        raise ValueError("expected array of objects")
    keys=sorted({k for row in rows for k in row})
    return {"format":"w21-table-v1","keys":keys,"rows":[
        [[i,row[k]] for i,k in enumerate(keys) if k in row] for row in rows]}

def expand(obj):
    if obj["format"]!="w21-table-v1": raise ValueError("unknown codec")
    keys=obj["keys"]
    if len(set(keys))!=len(keys) or any(not isinstance(k,str) for k in keys): raise ValueError("bad keys")
    out=[]
    for cells in obj["rows"]:
        row={}
        for i,v in cells:
            if type(i) is not int or not 0<=i<len(keys) or keys[i] in row: raise ValueError("bad cell")
            row[keys[i]]=v
        out.append(row)
    return out

def gz(x):
    return gzip.compress(json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode(),mtime=0)

def benchmark(rows):
    table=compact(rows)
    original=gz(rows)
    encoded=gz(table)
    restored=expand(json.loads(gzip.decompress(encoded)))
    if restored!=rows: raise ValueError("roundtrip mismatch")
    return dict(original_bytes=len(original),table_bytes=len(encoded),
        preferred="table" if len(encoded)<len(original) else "original",
        ratio=len(encoded)/len(original),roundtrip=True)
