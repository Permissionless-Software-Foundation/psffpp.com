---
title: Pin a file over the BCH rail with plain REST calls
description: "The exact HTTP requests an app makes to pin a file and pay in BCH — quote, upload, pay, claim, verify. No CLI, no library required."
sidebar_position: 8
---

**The BCH rail is plain REST.** Any app — Flutter, mobile, embedded, a shell script with
`curl` — can pin a file and pay in BCH satoshis with five HTTP calls. No account, no API
key. This page is the wire-level contract; if you use the
[`file-stage-cli`](https://github.com/Permissionless-Software-Foundation/file-stage-cli)
instead, follow the [agent quickstart](/docs/agent-quickstart) — the CLI wraps exactly
these calls.

## The five calls

| # | Call | Purpose | Cost |
|---|------|---------|------|
| 1 | `POST /ipfs/upload` | Upload the file, get its CID | free |
| 2 | `GET /ipfs/payment-address` | Payout address + current rate + flat minimum | free |
| 3 | send a BCH transaction | Pay the quoted sats to the payout address | the quote |
| 4 | `POST /ipfs/createPinClaim` | Anchor the payment to the CID on-chain | free |
| 5 | `GET /ipfs/pin-status/<cid>` | Verify the pin landed | free |

Public hosts (mainnet):

- **Stager (upload + claim):** `https://file-stage.fullstack.cash`
- **Pin service (pricing + status):** `https://free-bch.fullstack.cash`

The newer `https://file-hosting.cashstack.nl` currently serves the **x402 / USDC rail**
(paid pinning in USDC on Base, see [x402 Base pinning](/docs/x402-base-pinning)). Its BCH
quote endpoint returns `501` — BCH developers should use the hosts above.

## Step 1 — Upload (free)

```bash
curl -s -F 'file=@myfile.bin' https://file-stage.fullstack.cash/ipfs/upload
# {"cid":"bafkreigwapgqz27pvgz5ijuowij3j4afhnijdniqpe4p7ns7snjzbv624mifd2a"}
```

The returned CID is authoritative. The bytes are public from the moment upload returns —
payment buys pinning, not confidentiality.

## Step 2 — Quote (free)

```bash
curl -s https://free-bch.fullstack.cash/ipfs/payment-address
```

```json
{
  "address": "bitcoincash:pvgwrxah5cftxj0upwp04py5qzwqy9hj0xy89svmjw8s9zr90r9tu4xdjnl82",
  "satsPerMb": 5700,
  "minPaymentSats": 4000,
  "pricingFormula": "required = max(ceil(fileSizeBytes / 1000000 * satsPerMb), minPaymentSats)",
  "validFromHeight": 983130,
  "success": true
}
```

Quote **client-side** with the normative formula:

```
requiredSats = max(ceil(fileSizeBytes / 1000000 × satsPerMb), minPaymentSats)
```

A quote is **never below `minPaymentSats`** (currently 4,000 sats) and the metered charge
is per whole MB (**ceil**). A 95 KB file quotes 4,000 sats, not ~540.

> **Quote from the pin service's `GET /ipfs/payment-address`.** It is the authoritative
> pricing surface — it publishes `satsPerMb`, `minPaymentSats`, and the formula itself, so
> you can price client-side without an extra request per file. The stager's
> `POST /ipfs/getPaymentAddr` is a convenience wrapper that now applies the same ceil +
> minimum (fixed server-side in the 12-26 redeploy; before that it pro-rated decimal MB
> with no floor — a ~95 KB file quoted ~540–570 sats depending on exact size; the
> observed Flutter case quoted 570).

### Why the minimum matters when sending

Paying a tiny, exact amount (a few hundred sats) puts your transaction in the
dust/fee-noise zone: wallet-built transactions paying an exact micro-quote commonly fail
to broadcast because the **change output falls below the dust threshold** or the fee
estimate is too tight. The 4,000-sat floor keeps quotes clear of that zone. If you must
send a small amount anyway, make sure your change output is ≥ 546 sats or send without
change.

## Step 3 — Pay

Send `requiredSats` to the quoted `address` from any BCH wallet. You get a **payment
txid** — that single string is what ties your money to your pin. Keep it.

## Step 4 — Claim (free)

```bash
curl -s -H "Content-Type: application/json" -X POST \
  -d '{ "cid": "bafkreigwapgqz27pvgz5ijuowij3j4afhnijdniqpe4p7ns7snjzbv624mifd2a",
        "filename": "images.jpeg",
        "paymentTxid": "<your-payment-txid>" }' \
  https://file-stage.fullstack.cash/ipfs/createPinClaim
```

**Field naming — read this once:**

| Field | Where | Meaning |
|-------|-------|---------|
| `paymentTxid` (request, lowercase — exact) | step 4 body | The BCH transaction from step 3 that paid the payout address. Omitting it, or spelling it `paymentTxId`, returns `422 {"message":"paymentTxid required to create a pin claim."}` — the service does not hint at a case mismatch. |
| `paymentTxid` (response) | step 4 response | The **same** value you sent, echoed back. |
| `claimTxid` (response) | step 4 response | The **new** pin-claim transaction that anchors `paymentTxid` + CID + filename in an on-chain `OP_RETURN`. Different txid, different role. |
| `proofOfBurnTxid` | `pin-status` record | The wire field name kept from the v1 token-burn path; the value is your BCH payment txid. |

So: one identifier (`paymentTxid`) always means *the tx that paid for the pin*; the claim
has its own identity (`claimTxid`). If your code passes the claim txid where a payment
txid belongs (or vice versa), the claim validation fails closed.

Response on success:

```json
{ "success": true, "paymentTxid": "<your-payment-txid>", "claimTxid": "<new-claim-txid>" }
```

## Step 5 — Verify

```bash
curl -s https://free-bch.fullstack.cash/ipfs/pin-status/bafkreigwapgqz27pvgz5ijuowij3j4afhnijdniqpe4p7ns7snjzbv624mifd2a
```

`dataPinned: true` means the bytes are pinned and retrievable. Retrieval surfaces: the
public pin-service gateway (`/ipfs/view/<cid>`, `/ipfs/download/<cid>`) and the
best-effort Lighthouse mirror (`https://gateway.lighthouse.storage/ipfs/<cid>` — a bonus,
never a promise).

## If a step dies after the payment

Do **not** re-pay. The payment txid is the durable artifact: re-running step 4 with the
same `cid` + `paymentTxid` finishes the same payment. A CID that already has a valid claim
short-circuits before charging anything, so the retry is safe.
