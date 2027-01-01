---
title: Pin a file with x402 (USDC on Base)
description: "No BCH wallet needed: pay per pin in USDC on Base via the x402 protocol. Council-set pricing, dynamic per-request quotes, on-chain receipts."
sidebar_position: 3
---

**Pay per pin in USDC on Base.** The x402 protocol lets an agent or app pay for a PSFFPP pin with
a single HTTP call — no account, no API key, no BCH wallet required. The stager quotes a price in
the HTTP 402 response, your client signs a USDC payment, and you get back an on-chain BCH pin
claim plus the x402 settlement receipt.

The base URL for the public stager is **`https://file-hosting.cashstack.nl`**.

## How it works

1. **Discovery** — `GET https://file-hosting.cashstack.nl/.well-known/x402` returns the x402 v2
   manifest: network (`eip155:8453`, Base mainnet), the USDC asset, the `payTo` collection
   address, dynamic pricing info and the EIP-712 domain (`USD Coin`, version `2`).
2. **Stage the file** — `POST https://file-hosting.cashstack.nl/ipfs/upload` (multipart form,
   field `file`) returns the CID.

   > **Staging publishes the file.** The moment the upload returns a CID the bytes are
   > retrievable — via any IPFS gateway or the pin-service download route
   > (`GET https://free-bch.fullstack.cash/ipfs/download/<cid>`) — *before* any payment,
   > claim or settlement. Payment buys pinning, replication and the on-chain claim, not
   > confidentiality. Do not upload secrets or private documents.
3. **Claim the pin** — `POST https://file-hosting.cashstack.nl/ipfs/generatePinClaim` with
   `{ "cid": "...", "filename": "..." }`:
   - without payment → **HTTP 402** with a `PAYMENT-REQUIRED` header (base64 JSON): scheme
     `exact`, network `eip155:8453`, amount, USDC asset contract, `payTo`, EIP-712 `extra`
   - sign an EIP-3009 (`transferWithAuthorization`) payment for the quoted amount and retry with
     the `PAYMENT-SIGNATURE` header → **HTTP 200** with receipts:
     ```json
     {
       "success": true,
       "paymentTxid": "<bch-payment-txid>",
       "claimTxid": "<psffpp-claim-txid>",
       "x402PaymentRef": "0x…",
       "settlement": { "success": true, "transaction": "0x…" }
     }
     ```

   > **The filename is public.** The pin claim's on-chain `OP_RETURN` is
   > `6a04 00510000 <32-byte payment txid> <cid> <filename>`, so the `filename` you
   > pass here is visible to anyone reading the BCH blockchain. Choose filenames
   > accordingly — payment buys pinning and replication, not confidentiality of
   > filenames.
4. **Verify later** — look up `claimTxid` on any BCH explorer, or verify the pin from the
   `cid` via the [Pin verification](https://github.com/Permissionless-Software-Foundation/psffpp.com/blob/main/docs/verify-pins.py)
   tools. `GET https://free-bch.fullstack.cash/ipfs/pin-status/<cid>` returns the pin record
   (`claimTxid`, `proofOfBurnTxid`, `dataPinned`, `lighthouseStatus`). **A 404 there means the
   CID has not been claimed yet** — a staged file with no pin is not an error; do not read a 404
   as an upload failure.

   **A receipt is not proof of availability.** `claimTxid` and the x402 settlement
   prove the payment happened and a pin claim was published on-chain — not that the
   bytes are retrievable. Verify availability by fetching the bytes (any IPFS
   gateway, or `GET https://free-bch.fullstack.cash/ipfs/download/<cid>`) and by
   checking `GET https://free-bch.fullstack.cash/ipfs/pin-status/<cid>`.

## Reference client

The stager repo ships a single-file client that implements the whole flow (402 → sign → retry):

- [`examples/x402-pin-client.mjs`](https://github.com/Permissionless-Software-Foundation/ipfs-file-stager/blob/master/examples/x402-pin-client.mjs)
- an end-to-end canary runner:
  [`scripts/canary-x402-pin.mjs`](https://github.com/Permissionless-Software-Foundation/ipfs-file-stager/blob/master/scripts/canary-x402-pin.mjs)

Configuration is environment-only: `STAGER_URL`, `EVM_PRIVATE_KEY` (the Base wallet key that pays
in USDC), optional `BASE_RPC_URL`. Never commit key values.

## Pricing

Pricing follows the **PSFFPP council**, which sets `satsPerMb` on-chain per epoch (for example, repriced to 5,700 sats/MB in 12/26). For each request the stager computes:

```
sats  = max(ceil(bytes * satsPerMb / 1e6), 4000)      # flat 4,000-sat minimum payment
usd   = (sats / 1e8) × BCH/USD × 1.1                   # 1.1 = buffer over spot
usdc  = max(usd, 0.01)                                 # minimum charge 0.01 USDC
```

The exact quoted amount is always in the 402 response — read it from there, it is authoritative
for that request. Because pricing comes from the council surface, repricing takes effect without
any redeploy.

## Facilitators

The stager accepts x402 payments verified by **Coinbase CDP** (primary), with **dexter** and
**payai** as fallbacks. Any x402 v2 client works — the exact scheme on Base uses USDC's
EIP-3009 signature, so no gas is needed from the client for settlement.

## What is anchored where

| Where | What |
|---|---|
| Base | USDC payment → the stager's collection address (`settlement.transaction`) |
| BCH | payment to the council pool + the PSFFPP pin claim (`paymentTxid`, `claimTxid`) |
| Stager ledger | settlement record linking the x402 payment reference to both BCH txids (replay-protected) |

The stager funds the BCH claim from its own operating wallet, so an x402 client never touches
BCH. The council is paid in BCH by the stager; the operator periodically converts collected USDC
to BCH to top the wallet up.
