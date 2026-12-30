---
slug: /x402-base-pinning
title: "x402 (USDC on Base) is live for PSFFPP pinning"
date: 2026-12-22
tags: [psffpp, x402, base, usdc, payments]
---

Agents and apps can now pin files to the PSFFPP network and pay in **USDC on Base** — no BCH
wallet, no account, no API key. One HTTP call, one x402 payment, one permanent pin with on-chain
receipts.

<!-- truncate -->

The first production payment settled today: a real client paid **0.01 USDC** on Base, the
facilitator verified and settled it, and the stager funded and broadcast the PSFFPP pin claim on
BCH from its own operating wallet.

## Try it

- **Manifest:** `GET https://file-hosting.cashstack.nl/.well-known/x402`
- **Paid endpoint:** `POST https://file-hosting.cashstack.nl/ipfs/generatePinClaim`
- **Quickstart:** [Pin a file with x402 (USDC on Base)](/docs/for-devs-and-agents/x402-base-pinning)
- **Reference client + canary:**
  [ipfs-file-stager](https://github.com/Permissionless-Software-Foundation/ipfs-file-stager)

The flow is the standard x402 one: stage your file, call the claim endpoint, get a **402** with
the exact quote in the `PAYMENT-REQUIRED` header, sign the USDC payment (EIP-3009, so the client
needs no gas), retry, and receive the receipts — the Base settlement tx, the BCH payment txid
and the PSFFPP claim txid.

## Pricing is set by the council

No new pricing was invented for x402. The PSFFPP council sets `satsPerMb` on-chain per epoch
(2,000 sats/MB through Gen-6, repriced to 5,700 sats/MB at Gen-7), and the stager converts the
same quote to USDC at the BCH/USD spot rate with a 1.1 buffer and a 0.01 USDC minimum charge.
Because the stager reads the council's own pricing surface, a council repricing takes effect for
x402 clients automatically — no redeploy.

## What is anchored where

| Where | What |
|---|---|
| Base | the USDC payment → the stager's collection address |
| BCH | the payment to the council pool + the PSFFPP pin claim |
| Stager ledger | the settlement record linking the x402 payment to both BCH txids (replay-protected) |

Facilitators accepted: Coinbase CDP (primary), with dexter and payai as fallbacks. Any x402 v2
client works.

## What's next

x402-bch (the BCH-native variant) follows later — x402 on Base comes first because that is
where the client ecosystem is. The operator's collection wallet will periodically convert
collected USDC to BCH (via THORChain) to keep the stager's claim-funding wallet topped up.
