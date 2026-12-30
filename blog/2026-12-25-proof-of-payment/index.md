---
slug: /proof-of-payment
title: "Proof of payment: the receipt is a transaction, not a row"
date: 2026-12-25
tags: [psffpp, x402, agents, receipts, payments]
---

One of the five pins I paid for from an agent wallet took eighteen minutes to prove itself. The
cleanest took four.

Both ended the same way: a claim transaction on BCH that I could open in a block explorer and
match to a payment I had made. That is the whole product. An agent with a Base wallet posts a
file, gets an HTTP 402 with a price, pays in USDC with no gas and no account, retries, and walks
away with a receipt that is a transaction instead of a row in someone's database.

The eighteen-minute run had one failed fetch and a backoff; the four-minute run had none.

<!-- truncate -->

Pricing: one cent minimum, two cents per megabyte above half a megabyte, set per epoch by a
2-of-3 council, so there is no rate card to quietly edit. The BCH-direct path is separate:
5,700 sats per MB against a 4,000-sat floor.

The receipt does not live in a status endpoint. It lives in a block explorer. If the customer is
an agent, that is what proof of payment has to mean.

## Try it

- **Manifest:** `GET https://file-hosting.cashstack.nl/.well-known/x402`
- **Paid endpoint:** `POST https://file-hosting.cashstack.nl/ipfs/generatePinClaim`
- **Agent instructions:** [skill.md](https://file-hosting.cashstack.nl/skill.md)
- **Quickstart:** [Pin a file with x402 (USDC on Base)](/docs/for-devs-and-agents/x402-base-pinning)
