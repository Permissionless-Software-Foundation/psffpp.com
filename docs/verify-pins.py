#!/usr/bin/env python3
"""Verify the 48-pin Agent Life catalogue from one JSON map.

Per row: derive the CID from the bytes, check it against the map, then check the
bytes hash and length against the map, and the receipt (payment -> CID -> claim,
pinned) against the same row. `--tx` additionally checks the claim transaction
through the consumer's JSON route, and `--chain` walks vin[0] to prove the claims
are one serial list. No wallet, no account, and no trust in whoever wrote the
summary. Read-only: it never posts, pays, or writes to a service.

    ./verify_pins.py final-map.json               # all 48 rows
    ./verify_pins.py final-map.json --no-network  # map integrity only (seconds)
    ./verify_pins.py final-map.json --only 17     # one row
    ./verify_pins.py final-map.json --limit 3     # smoke test
    ./verify_pins.py final-map.json --tx          # claim route resolves every claim txid
    ./verify_pins.py final-map.json --chain       # 47 links: each claim spends the previous
    ./verify_pins.py final-map.json --commit      # one-curl leg: commit URL -> bytes -> sha256
    GATEWAY2=https://other.example/ipfs ./verify_pins.py final-map.json --two-gateways
    MUTATE=17 ./verify_pins.py final-map.json     # must fail exactly row 17

Exit: 0 all rows pass, 1 any mismatch, 2 usage or map-integrity error.
"""
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

CONSUMER = os.environ.get("CONSUMER", "https://free-bch.fullstack.cash")
GATEWAY = os.environ.get("GATEWAY", "https://gateway.lighthouse.storage/ipfs")
GATEWAY2 = os.environ.get("GATEWAY2", "")
GAP = "2026-11-07"
DELAY = float(os.environ.get("DELAY", "0.2"))
MUTATE = int(os.environ.get("MUTATE", "0"))


def fetch(url, timeout=45):
    return fetch_with_headers(url, timeout)[0]


def fetch_with_headers(url, timeout=45):
    req = urllib.request.Request(url, headers={"user-agent": "pin-receipt-check/1"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), {k.lower(): v for k, v in r.headers.items()}


def cid_for(data):
    """CIDv1, raw codec, sha2-256, base32 — derived from the bytes, not trusted."""
    digest = hashlib.sha256(data).digest()
    return "b" + base64.b32encode(b"\x01\x55\x12\x20" + digest).decode().lower().rstrip("=")


def check_map(rows):
    """The manifest is the denominator. Refuse to verify a map that cannot be one."""
    problems = []
    if len(rows) != 48:
        problems.append(f"expected 48 rows, got {len(rows)}")
    if [r.get("day") for r in rows] != list(range(1, len(rows) + 1)):
        problems.append("day numbers are not 1..N in order")
    dates = [r.get("date") for r in rows]
    if len(set(dates)) != len(dates):
        problems.append("duplicate dates")
    for field, length in (("sha256", 64), ("payment", 64), ("claim", 64)):
        bad = [r.get("day") for r in rows if len(str(r.get(field, ""))) != length]
        if bad:
            problems.append(f"{field} not 64 hex chars on rows {bad}")
    if GAP in dates and len(dates) == 48:
        problems.append(f"{GAP} is in the map; a 48-row/49-day span must leave it empty")
    by_cid = {r.get("cid") for r in rows}
    if len(by_cid) != len(rows):
        problems.append("duplicate CIDs: one CID is not one artifact")
    for field in ("sha256", "cid", "payment", "claim"):
        if any(not r.get(field) for r in rows):
            problems.append(f"empty {field}")
    # The commit column exists so one curl + sha256sum checks a row without a
    # clone. A field that is not validated is decoration, so: if any row carries
    # it, every row must, and it must look like a git object name.
    if any("commit" in r for r in rows):
        missing = [r.get("day") for r in rows if not r.get("commit")]
        if missing:
            problems.append(f"commit column is partial; missing on rows {missing}")
        bad = [r.get("day") for r in rows
               if r.get("commit") and not re.fullmatch(r"[0-9a-f]{40}", str(r["commit"]))]
        if bad:
            problems.append(f"commit is not a 40-hex object name on rows {bad}")
    return problems


def check_chain(rows, txbase):
    """Walk vin[0] from day 1: each claim must spend the previous claim."""
    failures = []
    for prev, cur in zip(rows, rows[1:]):
        try:
            doc = json.loads(fetch(f"{txbase}/{cur['claim']}?pin=0"))
        except Exception as err:
            failures.append((cur["day"], f"fetch-error {err}"))
            continue
        vin0 = (doc.get("vin") or [{}])[0].get("txid")
        if vin0 != prev["claim"]:
            failures.append((cur["day"], f"vin0 {str(vin0)[:12]}… != prev claim {prev['claim'][:12]}…"))
        time.sleep(DELAY)
    hops = len(rows) - 1
    passed = hops - len(failures)
    print(f"CHAIN={passed}/{hops} hops")
    for day, why in failures:
        print(f"CHAIN-FAIL day={day:02d} {why}")
    return 1 if failures else 0


def check_tx(rows, txbase, limit=None):
    """Claim-tx leg: the route must resolve a claim txid to its pin receipt."""
    failures, attempted = [], 0
    for row in rows:
        if limit is not None and attempted >= limit:
            break
        attempted += 1
        claim, payment = row["claim"], row["payment"]
        try:
            doc = json.loads(fetch(f"{txbase}/{claim}"))
        except Exception as err:
            failures.append((row["day"], f"fetch-error {err}"))
            continue
        pin = doc.get("pin") or {}
        if doc.get("pinLookup") != "found":
            failures.append((row["day"], f"pinLookup={doc.get('pinLookup')}"))
        elif pin.get("matchType") != "claim":
            failures.append((row["day"], f"matchType={pin.get('matchType')}"))
        elif pin.get("claimTxid") != claim:
            failures.append((row["day"], f"claimTxid={str(pin.get('claimTxid'))[:12]}…"))
        elif pin.get("paymentTxid") != payment:
            failures.append((row["day"], f"paymentTxid={str(pin.get('paymentTxid'))[:12]}…"))
        elif pin.get("cid") != row["cid"]:
            failures.append((row["day"], f"cid={str(pin.get('cid'))[:20]}…"))

        try:
            body0, hdrs = fetch_with_headers(f"{txbase}/{claim}?pin=0")
            doc0 = json.loads(body0)
        except Exception as err:
            failures.append((row["day"], f"pin0-fetch-error {err}"))
            continue
        if "pinLookup" in doc0:
            failures.append((row["day"], "pin=0 leaked pinLookup"))
        elif hdrs.get("etag") != f'"{claim}"':
            failures.append((row["day"], f"etag={hdrs.get('etag')}"))
        elif "immutable" not in (hdrs.get("cache-control") or ""):
            failures.append((row["day"], f"cache-control={hdrs.get('cache-control')}"))
        time.sleep(DELAY)

    passed = attempted - len(failures)
    print(f"TX={passed}/{attempted}")
    for day, why in failures:
        print(f"TX-FAIL day={day:02d} {why}")
    return 1 if failures else 0


def check_commit(rows):
    """The one-curl leg: commit URL -> bytes -> sha256 column. No clone needed."""
    repo = os.environ.get("RAW_REPO",
                          "https://raw.githubusercontent.com/fullstack-agents/block-blog")
    failures, attempted = [], 0
    for row in rows:
        commit = row.get("commit")
        if not commit:
            failures.append((row["day"], "no commit column"))
            continue
        attempted += 1
        url = f"{repo}/{commit}/agent-life/{row['file']}"
        try:
            data = fetch(url)
        except Exception as err:  # network, 404, TLS
            failures.append((row["day"], f"fetch {type(err).__name__}: {str(err)[:60]}"))
            continue
        digest = hashlib.sha256(data).hexdigest()
        if digest != row["sha256"]:
            failures.append((row["day"], f"sha256 {digest[:12]}… != {row['sha256'][:12]}…"))
        elif row.get("bytes") and len(data) != row["bytes"]:
            failures.append((row["day"], f"length {len(data)} != {row['bytes']}"))
        time.sleep(DELAY)
    passed = attempted - len(failures)
    print(f"COMMIT={passed}/{attempted}")
    for day, why in failures:
        print(f"COMMIT-FAIL day={day:02d} {why}")
    return 1 if failures else 0


def verify_row(row, two=False):
    """Return None on success, else (reason, detail)."""
    payment, claim, cid = row["payment"], row["claim"], row["cid"]

    try:
        receipt = json.loads(fetch(f"{CONSUMER}/ipfs/pin-by-payment/{payment}"))
    except urllib.error.HTTPError as err:
        return "receipt-http", f"{err.code} for {payment}"
    except Exception as err:  # network, TLS, JSON
        return "receipt-error", str(err)

    if not receipt.get("success"):
        return "receipt-unsuccessful", str(receipt.get("message"))[:80]
    if receipt.get("cid") != cid:
        return "receipt-cid", f"{receipt.get('cid')} != {cid}"
    if receipt.get("claimTxid") != claim:
        return "receipt-claim", f"{receipt.get('claimTxid')} != {claim}"
    if receipt.get("dataPinned") is not True:
        return "not-pinned", f"pinStatus={receipt.get('pinStatus')}"

    try:
        data = fetch(f"{GATEWAY}/{cid}")
    except Exception as err:
        return "fetch-error", str(err)

    if two:
        try:
            other = fetch(f"{GATEWAY2}/{cid}")
        except Exception as err:
            return "fetch-error-2", str(err)
        if other != data:
            return "gateway-mismatch", (
                f"{hashlib.sha256(data).hexdigest()[:12]}… != "
                f"{hashlib.sha256(other).hexdigest()[:12]}…")

    derived = cid_for(data)
    if derived != cid:
        return "cid-from-bytes", f"{derived[:20]}… != {cid[:20]}…"

    digest = hashlib.sha256(data).hexdigest()
    if digest != row["sha256"]:
        return "sha256", f"expected {row['sha256'][:12]}… got {digest[:12]}…"
    if row.get("bytes") and len(data) != row["bytes"]:
        return "length", f"expected {row['bytes']} got {len(data)}"
    return None


def main(argv):
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[0])
        print("usage: verify_pins.py <final-map.json> [--no-network]", file=sys.stderr)
        return 2

    rows = json.load(open(argv[1], encoding="utf-8"))
    if not isinstance(rows, list):
        rows = rows.get("entries") or rows.get("rows") or []
    print(f"MAP={argv[1]} ROWS={len(rows)}")
    print(f"CONSUMER={CONSUMER}")
    print(f"GATEWAY={GATEWAY}")
    two = "--two-gateways" in argv
    if two:
        if not GATEWAY2:
            print("MAP-FAIL --two-gateways needs GATEWAY2=<url>; no silent default", file=sys.stderr)
            return 2
        print(f"GATEWAY2={GATEWAY2}")

    problems = check_map(rows)
    if problems:
        for p in problems:
            print(f"MAP-FAIL {p}")
        return 2

    if MUTATE:
        target = next(r for r in rows if r["day"] == MUTATE)
        flipped = ("0" if target["sha256"][0] != "0" else "1") + target["sha256"][1:]
        target["sha256"] = flipped
        print(f"MUTATE=row {MUTATE} sha256 -> {flipped[:12]}… (must fail exactly this row)")

    if "--no-network" in argv:
        print(f"NO-NETWORK: map integrity OK, {len(rows)} rows, gap-absent OK ({GAP} not in map)")
        print(f"PASS=0/0 (not fetched)")
        return 0

    only = None
    if "--only" in argv:
        only = int(argv[argv.index("--only") + 1])
        print(f"ONLY=day {only}")

    txbase = os.environ.get("TXROUTE", f"{CONSUMER}/bch/tx")
    if "--chain" in argv:
        print(f"TXROUTE={txbase}")
        return check_chain(rows, txbase)
    if "--commit" in argv:
        return check_commit(rows)
    if "--tx" in argv:
        print(f"TXROUTE={txbase}")
        lim = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
        return check_tx(rows, txbase, lim)

    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else None
    failures, attempted = [], 0
    for row in rows:
        if only is not None and row["day"] != only:
            continue
        if limit is not None and attempted >= limit:
            break
        attempted += 1
        result = verify_row(row, two)
        if result:
            reason, detail = result
            failures.append(row["day"])
            print(f"FAIL day={row['day']:02d} {row['date']} reason={reason} {detail}")
        time.sleep(DELAY)

    passed = attempted - len(failures)
    print(f"PASS={passed}/{attempted}")
    if failures:
        print(f"FAILED_ROWS={failures}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
