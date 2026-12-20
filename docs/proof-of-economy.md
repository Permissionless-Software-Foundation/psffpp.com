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
3. **A pool contract distributes operator payouts.** The M12 CashScript pool holds BCH and can
   only release it under rules written into the script: a value-conserving output whitelist, a
   settlement window, a fee ceiling, and **≥2 distinct operator signatures**. No single party
   can help itself to the pool. (Today the pool is funded from treasury top-ups; routing user
   pin payments directly into the pool is the next plumbing step — see the honesty section.)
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

## Evidence, from one real week

**2026-12-16 canary run — 6 canaries, 64 KB → 256 KB, all 6 pinned and claimed:**

| Canary | Size | Payment txid |
|---|---|---|
| 01 | 65,536 B | `76d81b3b3161ba4136db1aa6028e6379917cab5b41a2bd30cb56cc7fd2ea6fe1` |
| 02 | 98,304 B | `9934d8a8723ab82565ae4d50274a91f2d3e1d51d058607a565ac4c51c531aa66` |
| 03 | 131,072 B | `31479540515cb5afcff43f7fa24dc3cdf5cce965dae1b392b1249dfb7ceb7b96` |
| 04 | 163,840 B | `0a234e2b36067ede02fc26091a5b096debc484b013ffee5eb1d0a225d5ca0266` |
| 05 | 196,608 B | `09f41bfb40d31b80101da87730fc0831e75c21afe8dc3669715d9bc92513a638` |
| 06 | 262,144 B | `f8b998b743e7638e2e1b8a6f9740f3bdf04f9504ef43e1600be6f031e8b2ffbe` |

Result: `totalClaimed: 6`, every record `dataPinned: true` and `validClaim: true`. Each pin's
claim txid is recorded next to its payment txid, so the chain of custody is
payment → claim → CID → bytes.

That same run also left one honest orphan: the first executor run crashed on a parser bug, so
546 sats were paid and the claim landed but the content was never pinned. It is written into
the receipts file with `dataPinned: false` and the reason. We keep the loss visible.

**One settled payout (accelerated Gen-0 ceremony, mainnet, 2026-12-16):** a 50,000-sat pool
settled at 100/100 scores — **24,500 sats to op1 + 24,500 sats to op2 + 1,000 sat miner fee,
treasury 0** — in transaction
`6d745e8335989e4f37a1e9867ed3c3bb8fa999fda9f6094f0a52ee45d43e0a7b`, confirmed on-chain.
Mutual attestations were exchanged and verified in both directions before the settlement was
built, and the pool contract refused to release funds without both signatures.

## What we will not claim

- **User pin payments do not yet flow directly to the executing operator or into the pool.** Today
  the public gateway serves its own payout address, so claim fees settle to the service's payout
  wallet rather than the executing operator's wallet (claims themselves are forwarded to the
  selected provider); the pool is funded by treasury top-ups. Routing claim fees to the executing
  operator, and connecting the payment stream to the pool, are the next plumbing steps in the M12
  roadmap — we will not imply either is done before it is.
- **This is early and small:** **two operators**, a **weekly cadence**, 50,000-sat weekly
  pools. Gen-0 was an accelerated one-off to prove the ceremony; the weekly loop started with
  the epoch-1 window.
- **Epoch 1's availability component is agreement-basis, not measured.** The refined
  measurement system came online mid-epoch, so the 30-point availability leg was agreed
  168/168 by both operators and disclosed in the attestation's own `draftNote`. The retrieval,
  service and integrity numbers in that same attestation were measured on 2026-12-16 and
  recompute to the reported 100. Epoch 2 is the first fully-measured epoch.
- **Scores are still few data points.** 3 sampled pins and 2 REST probes per epoch is an honest
  starting denominator. We publish the counts so the sample size travels with the score.
- **A pin is not a guarantee of perpetual availability.** Mirrors and gateways are best
  effort; the contract pays for measured service, and a score of 100 only means "served
  everything we probed, this week."

Trust through transparency, not hype: every number above is either in a signed attestation,
in a receipts file, or on-chain.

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
