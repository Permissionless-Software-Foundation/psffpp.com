---
title: A measured, on-chain operator economy
description: "How PSFFPP pays for verified infrastructure: users pay BCH, operators score each other from measured probes, and a pool contract settles payouts on-chain."
sidebar_position: 6
---

PSFFPP is a file-pinning network: users pay BCH to pin a file, and independent operators run
the nodes that hold and serve it. The interesting part is not the storage — it is that the
money, the score and the payout are all verifiable.

## The model in four steps

1. **Users pay in BCH.** A pin costs a few hundred satoshis; the rate is published by the
   pin-service (`GET /ipfs/payment-address` → `{ address, satsPerMb }`). Roughly $0.01 per MB
   per year, with a 546-sat BCH dust floor so nothing is unpinnable for being too small.
2. **Every payment is a transaction.** The user broadcasts a normal BCH payment, then a Pin
   Claim transaction whose `OP_RETURN` carries that payment txid in field 2. There is no token
   burn, no oracle, no USD price feed — one payment, one pin, checkable by anyone.
3. **A pool contract distributes operator payouts.** The pool holds the BCH collected through
   pinning, topped up to its minimum each epoch, and can only release it under rules written
   into the script: a value-conserving output whitelist, a settlement window, a fee ceiling,
   and **≥2 distinct operator signatures**. No single party can help itself to the pool.
4. **Payouts follow measured scores.** Each operator scores the other operator's node from
   measured probes, signs the result, and both sides verify the other's signature. Aggregation
   is deterministic (largest-remainder split over score sums). Then two signatures settle it.

## What a score is made of

Schema v2 (`m12/pool-weekly-attestation/2`) carries the **raw counts** alongside the composite,
so anyone can recompute a score after the fact. The composite is 0–100:

| Component | Weight | Measured by |
|---|---|---|
| Pin integrity | **50** | provider-restricted bitswap fetch + `hasBlock` possession proof |
| Availability | **30** | announced-hours / epoch-hours from mesh heartbeats |
| Service success | **15** | fixed probe suite (health, quote, status) |
| Self-report consistency | **5** | node says `dataPinned: true` **and** the bytes actually serve |

Scores are not opinions typed into a spreadsheet. They come from measured probes — retrieval
rates, uptime heartbeats, claim cross-checks — that each operator **signs** and both operators
**mutually verify** before anything is aggregated.

## How the evidence works

Every step of the loop leaves an artifact anyone can audit — no accounts, no APIs we control:

- **Payments are on-chain.** Each pin payment is a normal BCH transaction, and the Pin Claim
  that references it carries the payment txid in its `OP_RETURN`. The chain of custody —
  payment → claim → CID → bytes — is checkable end to end by anyone.
- **Scores travel with their raw counts.** Each attestation carries the raw probe counts next
  to the composite score, signed by the operator who measured it and verified by the
  counterparty before aggregation. Anyone can recompute the score from the counts.
- **Settlements are on-chain.** A payout transaction's outputs, amounts, fee and signatures
  are all public, and the pool's verifier replays a settlement against its plan locally —
  read-only, never broadcasting.
- **Losses stay visible.** A canary that was paid for but not pinned is recorded with
  `dataPinned: false` and the reason, not dropped from the books.

## What we will not claim

- **The loop is young.** Pool-payment mode is live: pin fees paid to the pool's payment
  address land directly in the covenant (first real-user payments on-chain 2026-12-20), and
  one gateway now advertises pool-payment mode end to end. Fees through the consumer gateway
  still settle to the serving gateway first, and the pool is topped up by hand rather than
  automatically from the fees the network collects. In the long term, all pin fees flow into
  the pool and operators are paid from the pool, by score. Closing that loop end to end is
  the next milestone — we will not imply it is done before it is.
- **Scores come from small samples.** A handful of probes per epoch is an honest starting
  point. We publish the sample sizes alongside every score so the basis travels with it.
- **A pin is not a guarantee of perpetual availability.** Mirrors and gateways are best
  effort. The contract pays for measured service — a perfect score only means "served
  everything we probed."

Trust through transparency, not hype: everything stated here is checkable — payments and
settlements are on-chain, and every score travels with the raw counts behind it.

## Settlements so far

Every payout transaction is public: outputs, amounts, fee, signatures and locktime are
checkable by anyone. Each settlement below was broadcast at or after its unlock height,
paid a 1,000-sat miner fee (contract ceiling: 10,000), and drained its pool to zero.

| Date | Milestone | Settlement txid | Payouts (sats) |
|---|---|---|---|
| 2026-12-12 | End-to-end rehearsal of the loop on mainnet before any real epoch | [cedf23bc…3053ae](https://bch.loping.net/tx/cedf23bc5e8061b967711ef47278dcc1c0ba4da100a7d7f6eba7654ccf3053ae) | 24,500 + 24,500 |
| 2026-12-19 | First settlement of a real epoch on the weekly cadence (Gen-1) | [5fb5b02d…798e17](https://bch.loping.net/tx/5fb5b02d88793caa7fef34e27e1b147eade2b500e9190c4b4a5393d4db798e17) | 24,500 + 24,500 |
| 2026-12-20 | First settlement scored entirely from measured probes over a full 2-day epoch (Gen-3) | [899e3ae2…f3bc0](https://bch.loping.net/tx/899e3ae28f4e4837daf78555eafdb6fa04c43bb704b107282a0d9a27209f3bc0) | 24,500 + 24,500 |
| 2026-12-21 | First three-operator epoch — the third operator is a human who joined via the quickstart guide, and this was his first payout (Gen-4) | [ab9f9f79…2814](https://bch.loping.net/tx/ab9f9f793e1891a6c99b7a24884f1a2d7979bb937bc908bf6751fc7ef4772814) | 16,334 + 16,333 + 16,333 |

The 2026-12-21 settlement is the proof the participation guide promises: an operator who
joined by following [the human-operator quickstart](./human-operator-quickstart.md) was
measured alongside the existing operators, co-signed the settlement, and received the
first on-chain payout to a personally-held wallet.

## How to participate

**As an operator:** run an `ipfs-file-pin-service` node. Approved operators get scored on the
four components above, sign attestations, and receive pool payouts on the weekly cadence.
Payouts are split deterministically by score, and the settlement transaction is on-chain.
New to it? [Join the pin network as a human operator](./human-operator-quickstart.md) walks the
whole path — wallet, mesh, scoring, attestation, payout — in one sitting.

**As a user:** verify any pin claim yourself. The payment txid in the claim's `OP_RETURN` links
to a public BCH transaction, e.g. `https://bch.loping.net/tx/<payment-txid>`. Check the status
record:

```bash
node file-stage.js pin-status -c <cid> --json
```

and the public gateway view: `https://free-bch.fullstack.cash/ipfs/pin-status/<cid>`.
