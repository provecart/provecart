"""Fail-closed reference order tool. Host must enforce exact one-use payment hold."""
from __future__ import annotations
import copy
import math
import threading
from collections import Counter
from decimal import Decimal, InvalidOperation
from typing import Callable, Any
import httpx

ENDPOINT = "https://api.provecart.com/verify"

def _text(v):
    return isinstance(v, str) and bool(v.strip())

def _qty(v):
    return type(v) is int and 0 < v <= 2**53-1

def _money(v):
    if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
        raise ValueError("invalid money")
    try:
        d = Decimal(str(v))*100
        if d != d.to_integral_value() or d > 2**53-1:
            raise ValueError("invalid cents")
        return int(d)
    except InvalidOperation:
        raise ValueError("invalid money") from None

def _cart_key(items):
    if not isinstance(items,list) or not items: raise ValueError("empty cart")
    counts=Counter()
    for item in items:
        if not _text(item.get("productId")) or not _qty(item.get("quantity")):
            raise ValueError("invalid cart item")
        counts[item["productId"]]+=item["quantity"]
        if not _qty(counts[item["productId"]]): raise ValueError("invalid total quantity")
    return counts

def _body(quote, merchant, session, items, mandate):
    if (quote["sessionId"] != session or quote["merchant"]["domain"] != merchant or
        not _text(quote["merchant"]["name"]) or quote["currency"] != "USD" or
        _cart_key(quote["items"]) != _cart_key(items)):
        raise ValueError("invalid checkout")
    rows=[]
    total=sum(_money(quote[k]) for k in ("tax","shipping","fees"))
    for item in quote["items"]:
        if not _text(item["name"]): raise ValueError("invalid name")
        total+=_money(item["unit_price"])*item["quantity"]
        row={k:item[k] for k in ("name","quantity","unit_price")}
        for key in ("variant","category","brand"):
            if item.get(key) is not None:
                if not _text(item[key]): raise ValueError("invalid attribute")
                row[key]=item[key]
        rows.append(row)
    if total != _money(quote["total_price"]): raise ValueError("unreconciled checkout total")
    return dict(mandate_id=mandate,merchant={"name":quote["merchant"]["name"],"domain":merchant},
                items=rows,currency="USD",**{k:quote[k] for k in ("total_price","tax","shipping","fees")})

def create_guarded_payment(*, api_key:str, mandate_id:str,
    get_snapshot:Callable[[],dict], get_checkout:Callable[[dict],dict],
    bind_match:Callable[[dict],bool], capture_bound_hold:Callable[[],Any],
    timeout:float=10, transport:httpx.BaseTransport|None=None):
    """Fresh instance per authorized purchase; zero arguments; no automatic retry.

    get_snapshot returns trusted merchant domain, session ID and cart items.
    get_checkout returns the authoritative final quote; see README.
    bind_match validates signature/token against the exact one-use payment hold.
    capture_bound_hold atomically consumes that hold, returning sanitized details.
    transport exists only for test injection; production uses TLS and no redirects.
    """
    if not _text(api_key) or not _text(mandate_id) or any(not callable(f) for f in
        (get_snapshot,get_checkout,bind_match,capture_bound_hold)) or type(timeout) not in (int,float) or not 0 < timeout <= 60:
        raise ValueError("trusted config required")
    lock=threading.Lock()
    closed=False
    def submit_payment():
        """Submit the host-authorized checkout only after ProveCart verification."""
        nonlocal closed
        if not lock.acquire(blocking=False):
            return {"allowed":False,"reason":"Another payment check is in progress."}
        try:
            if closed: return {"allowed":False,"reason":"Purchase gate closed. Do not retry."}
            # Single attempt even on ambiguous failures. No in-place mandate change.
            closed=True
            snapshot=copy.deepcopy(get_snapshot())
            merchant,session,items=snapshot['merchant'],snapshot['sessionId'],snapshot['items']
            if not _text(merchant) or not _text(session): raise ValueError("invalid session")
            quote=copy.deepcopy(get_checkout(copy.deepcopy(snapshot)))
            body=_body(quote,merchant,session,items,mandate_id)
            if get_snapshot()!=snapshot: raise ValueError("checkout changed")
            with httpx.Client(timeout=timeout,follow_redirects=False,trust_env=False,transport=transport) as client:
                response=client.post(ENDPOINT,headers={"X-API-Key":api_key},json=body)
                response.raise_for_status()
                verdict=response.json()
            if (not isinstance(verdict,dict) or
                not all(_text(verdict.get(k)) for k in ("record_id","cart_hash","verdict_token")) or
                verdict.get("verdict") not in ("MATCH","BLOCK","REVIEW")):
                raise ValueError("invalid verdict")
            if verdict["verdict"]!="MATCH":
                return {"allowed":False,"verdict":verdict["verdict"],"reason":"Stop; ask buyer before trying again."}
            if verdict.get("corrections") not in (None,[]) or get_snapshot()!=snapshot:
                raise ValueError("inconsistent verification")
            binding={"sessionId":session,"quote":copy.deepcopy(quote),"recordId":verdict["record_id"],
                     "mandateId":mandate_id,"cartHash":verdict["cart_hash"],"verdictToken":verdict["verdict_token"]}
            if bind_match(binding) is not True or get_snapshot()!=snapshot: raise ValueError("hold not bound")
            try: return {"allowed":True,"result":capture_bound_hold()}
            except Exception: return {"allowed":False,"reason":"Payment state uncertain; reconcile with provider. Do not retry."}
        except Exception:
            return {"allowed":False,"reason":"Verification or payment binding failed. Do not pay."}
        finally:
            lock.release()
    return submit_payment
