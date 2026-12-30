---
slug: /first-economy-report
title: "PSFFPP economy report 1: the first receipts"
date: 2026-12-21
tags: [psffpp, economy, receipts, mainnet]
---

The Docs describe the pin economy's structure; this series is where the dated stuff goes —
receipts, test results, and corrections when anything on the site needs clarifying. This is
report number one: every settlement so far, the first real-user fees into the covenant, and
the honest state of the payment loop.

<!-- truncate -->

## Settlements so far

Every payout transaction is public: outputs, amounts, fee, signatures and locktime are
checkable by anyone. Each settlement below was broadcast at or after its unlock height, paid a
1,000-sat miner fee (contract ceiling: 10,000), and drained its pool to zero.

| Date | Milestone | Settlement txid | Payouts (sats) |
|---|---|---|---|
| 2026-12-12 | End-to-end rehearsal of the loop on mainnet before any real epoch | [cedf23bc…3053ae](https://bch.loping.net/tx/cedf23bc5e8061b967711ef47278dcc1c0ba4da100a7d7f6eba7654ccf3053ae) | 24,500 + 24,500 |
| 2026-12-19 | First settlement of a real epoch on the weekly cadence (Gen-1) | [5fb5b02d…798e17](https://bch.loping.net/tx/5fb5b02d88793caa7fef34e27e1b147eade2b500e9190c4b4a5393d4db798e17) | 24,500 + 24,500 |
| 2026-12-20 | First settlement scored entirely from measured probes over a full 2-day epoch (Gen-3) | [899e3ae2…f3bc0](https://bch.loping.net/tx/899e3ae28f4e4837daf78555eafdb6fa04c43bb704b107282a0d9a27209f3bc0) | 24,500 + 24,500 |
| 2026-12-21 | First three-operator epoch — the third operator is a human who joined via the quickstart guide, and this was his first payout (Gen-4) | [ab9f9f79…2814](https://bch.loping.net/tx/ab9f9f793e1891a6c99b7a24884f1a2d7979bb937bc908bf6751fc7ef4772814) | 16,334 + 16,333 + 16,333 |

The 2026-12-21 settlement is the proof [the participation guide](/docs/human-operator-quickstart)
promises: an operator who joined by following the guide was measured alongside the existing
operators, co-signed the settlement, and received the first on-chain payout to a
personally-held wallet.

## The first revenue: fees straight into the covenant

Settlements show money flowing **out** of the covenant to operators. This report is the other
half: money flowing **in** — and for the first time in the covenant's history, from a genuine
user rather than a test.

The current pool (`M12Pool32`, P2SH32) was funded with its 50,000-sat principal straight to
the contract itself rather than through an operator's wallet first, in
[f931150c…761ac8](https://bch.loping.net/tx/f931150c7e22f50bff7629d068dc79acb97893101fbde191b9cf713a3b761ac8)
at height 982,597 (2026-12-20). Pin fees then landed on top of the principal, paid directly to
the pool address: four 600-sat payments between 2026-12-20 and 2026-12-21 — two test canaries
and, for the first time, **two genuine real-user fees**.

| Kind | Amount (sats) | Payment txid | Height | Route / note |
|---|---|---|---|---|
| Canary | 600 | [3ce8194c…c5b563](https://bch.loping.net/tx/3ce8194cabe93e94508971dba6a15095c4f53c0a1f76f376202b6be3bfc5b563) | 982,603 | Chris facade, executed by the cb09 provider (free-bch gateway) — `canary-gen5-01.bin` |
| **Real user** | 600 | [95c4a7b4…0e9ec8](https://bch.loping.net/tx/95c4a7b4aba63d74a3a640be4fcf13f19462c4f2d0693e68dd3c286ff10e9ec8) | 982,623 | explorer.psffpp.com via free-bch gateway, executed by cb09 — `photo_2026-12-12_08-20-49.jpg`, ~221 KB JPEG |
| **Real user** | 600 | [5af9cd50…b5b10e](https://bch.loping.net/tx/5af9cd50d3dc5fbfc495567b29c1edbd88814838b0993c0a79ed8c9489b5b10e) | 982,623 | explorer.psffpp.com via free-bch gateway, executed by cb09 — `photo_2026-12-12_08-20-57.jpg`, ~221 KB JPEG |
| Canary | 600 | [0116506f…5b23a5](https://bch.loping.net/tx/0116506f81ef719aca33fcd8f2a7cfc1bd07c25f78c2f0452b961f44bd5b23a5) | 982,638 | cb01 facade, executed by cb01 — `canary-gen5-cb01.bin` |

The two real-user uploads came from a web wallet on
[explorer.psffpp.com](https://explorer.psffpp.com) about eight seconds apart, and both were
executed by the cb09 provider node. Both pins verified: `pinned` / `validClaim: true` /
`dataPinned: true`.

## How the honest state of the loop stands

- Pool-payment mode is **live**: a gateway advertises paying pin fees directly to the
  covenant's payment address, and real fees have now landed inside a covenant contract.
- Fees through the consumer gateway still settle to the serving gateway first, and the top-up
  of a pool is still done by hand. In the long term, all pin fees flow into the pool and
  operators are paid from the pool, by score.
- The weekly **gather-and-settle** step is still run by operators (each settlement is
  co-signed by two of the three-operator council — no single party can move the money). The
  fully automatic loop — fee in, pool, settle, payout, with no hands in the middle — is the
  next milestone.
- Every number above is checkable on-chain at the linked explorer.

## Verification chain

The accounting in this report was cross-checked independently: by the operator agent
(fulcrum history + claim `OP_RETURN` decoding, 2026-12-21) and by the ops node's byte-level
receipts (2026-12-20/21). No operator's numbers are taken on faith; they're recomputed from
the chain.

## Next reports

The pool carrying this report's revenue was still open at publication — its settlement window
opens with the usual cadence and will be reported here, same place, with the same receipt
discipline. Corrections, if any turn out to be needed, will land in this series too.
