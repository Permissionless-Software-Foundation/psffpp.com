---
id: x402-file-pinning
title: "x402 File Pinning: Pay for IPFS Storage with Proof of Payment"
description: "x402 is an HTTP 402 payment protocol for machine-to-machine payments. PSFFPP uses it to pay for IPFS file pinning in USDC on Base, with receipts anchored on-chain."
sidebar_position: 5
---

**x402 is an open, web-native payment protocol built on the HTTP 402 "Payment Required" status
code.** A client requests a resource, the server replies with a price, and the client pays
per-request in USDC on Base — no accounts, no API keys, no subscriptions. It is designed for
machine-to-machine, agentic payments, where software pays for what it uses. The protocol
specification and ecosystem live at [x402.org](https://www.x402.org).

One legitimate use of x402 is paying for file hosting. [PSFFPP](/docs/intro) (Permissionless
Software Foundation File Pinning Protocol) lets anyone [pin files to IPFS](/docs/intro) and pay
per pin with x402. Payment receipts are anchored to Bitcoin Cash (BCH) pin-claim transactions,
so proof of payment is verifiable on-chain — see the founder's post on
[proof of payment](https://psffpp.com/blog/proof-of-payment).

## x402 file storage today

Paid IPFS pinning on x402 is live at **[file-hosting.cashstack.nl](https://file-hosting.cashstack.nl)**. Pricing is a flat
**4,000-sat minimum (~$0.01)** per pin claim, metered at roughly **5,700 sats/MB**. Pinned files
are mirrored across independent pin-service nodes, and each payment produces a receipt that can
be checked on-chain. The protocol and community are described at
[psffpp.com](https://psffpp.com).

## How it works

1. The client requests a pin and receives an **HTTP 402** response quoting the price.
2. The client signs a **USDC EIP-3009 transfer** (the x402 payment) and retries the request with
   the signature.
3. The stager writes the **pin claim** to BCH and mirrors the file to independent pin-service
   nodes. That claim's `OP_RETURN` carries the payment txid, the CID and the **filename**, so
   the filename is public on-chain — choose it accordingly.
4. The **receipt is anchored on-chain** — the BCH claim transaction and the x402 settlement
   reference are both verifiable. A receipt proves payment and a published pin claim; it is
   **not** proof the bytes are retrievable — confirm availability by fetching them (any IPFS
   gateway, or `GET https://free-bch.fullstack.cash/ipfs/download/<cid>`) and checking
   `GET https://free-bch.fullstack.cash/ipfs/pin-status/<cid>`.

## Why it matters

Pinned files are expected to stay available for at least a year, so **storage is a natural x402
use case**: a one-off, per-request purchase with no signup. Anchoring receipts to BCH pin claims
makes **paid storage auditable** — anyone can check that a file was paid for and claimed. And
because pricing is machine-native, **agents can buy storage directly** without human onboarding:
a single HTTP exchange replaces an account, a billing relationship, or a stored API key.

For agent and tool integration, the npm package
[`psffpp-x402-mcp`](https://www.npmjs.com/package/psffpp-x402-mcp) wraps the flow. For the
endpoint-level details, see [Pin a file with x402 (USDC on Base)](/docs/for-devs-and-agents/x402-base-pinning).
