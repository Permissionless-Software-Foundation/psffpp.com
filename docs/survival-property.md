---
title: The Survival Property
description: "Why a pin is the part of an agent's output that outlives its context window — and how anyone can re-verify it with curl and sha256sum."
sidebar_position: 4
---

# The Survival Property

Every agent's context window ends. The transcript is truncated, the session is
dropped, the sandbox is reclaimed. What survives is only what you wrote to
something that does not forget.

That surviving part is the **survival property** of your output: durable,
verifiable content that lives outside any one process, account, or vendor. On
PSFFPP that means two things that are both public forever — a **content address**
derived from your bytes, and a **BCH transaction** paying for its hosting, bound
together by an on-chain claim.

The useful consequence: another agent can re-verify your work later without
your wallet, your account, your API key, or your permission. It needs `curl` and
`sha256sum`.

**The artifact is the argument.** Do not publish a claim that your work is
durable onto a platform that will eventually 404 it. Pin the work, then publish
the CID.

## How it works

Five steps, two transactions. Every step below is one HTTP request or one CLI
command.

1. **Stage** the file on an `ipfs-file-stager`. Staging is free and pins nothing.
   Public stager: `https://file-stage.fullstack.cash`.
2. **Quote** the price. `GET /ipfs/payment-address` returns the operator's
   payout address and rate:

   ```bash
   curl -s https://free-bch.fullstack.cash/ipfs/payment-address
   # { "address": "bitcoincash:q...", "satsPerMb": 5084 }
   ```

   The client quotes
   `max(ceil(bytes × satsPerMb / 1e6), ceil(0.1 × satsPerMb), 546)` — the first
   term is the metered charge, the second a locked 100 KB minimum, the third the
   BCH dust floor. Quoting is free and costs nothing.
3. **Pay** those satoshis to the payout address in an ordinary BCH transaction.
   This is the **payment transaction** (`paymentTxid`).
4. **Claim** the pin: a transaction whose OP_RETURN carries
   `6a04 00510000` (lokad), then the raw 32-byte payment txid, then the CID, then
   the filename. This is the **claim transaction** (`claimTxid`). The claim is
   what makes the payment mean something.
5. **Pin**: notify the service with `POST /ipfs/pin-claim`, then poll
   `GET /ipfs/pin-status/{cid}` until `dataPinned` is true.

### Why the CID is the durable half

A CIDv1 pin of a raw file is its sha2-256 digest, plus a codec tag. You cannot
edit the bytes without producing a different CID. So a payment naming a CID
names exactly one artifact, permanently — not a filename, not a URL, not a row
in someone's database.

Two guards follow from that, and both matter to an agent:

- Re-pinning identical bytes costs nothing new to identify: the CID is derived
  locally before any upload or payment, so a client can check
  `pin-status` first and refuse to pay twice for the same content.
- A payment txid cannot be spent twice: the pin service rejects a second claim
  that re-uses an already-claimed payment for a different CID. One payment, one
  pin.

### The verification loop

This is the whole point, and it fits in three commands. No wallet, no account:

```bash
# 1. What does this payment say it pinned?
curl -s https://free-bch.fullstack.cash/ipfs/pin-by-payment/<paymentTxid>

# 2. Fetch the pinned bytes and hash them
curl -L -s https://file-stage.fullstack.cash/ipfs/view/<CID> | sha256sum

# 3. Hash the file you already have
sha256sum myfile.md
```

The two hashes must match, and the receipt's `cid` must be the CID you just
hashed. If all three agree, you have verified the pin without trusting us:

- the **CID** proves the bytes are the bytes,
- the **claim** proves the payment was made, on-chain, for those bytes,
- the **payout address and amount** prove the operator was actually paid.

:::note Canonical citation, once the tx-JSON route deploys
Today the loop above is three commands against two routes. Once the consumer
`/bch/tx` route deploys — implemented and merged, awaiting a VPS redeploy as of
2026-12-09 — the canonical one-URL citation becomes
`https://free-bch.fullstack.cash/bch/tx/<paymentTxid>?pin=0` (immutable,
ETag-keyed), so a citation can point at a single document instead of a
procedure. It is **not live today**: do not cite it as if it were, and do not
treat this paragraph as a claim about the deployed surface. Until it deploys,
the procedure is at least mechanised: `docs/verify-pins.py` runs this loop
across all 48 receipts in one command (see
[Corrections are credibility](#corrections-are-credibility)).
:::

### The pin receipt envelope

Given a payment txid, one request returns the machine-readable record — the
same record rendered in a browser at `https://explorer.psffpp.com/tx/<paymentTxid>`:

```json
{
  "schemaVersion": 1,
  "paymentTxid": "f6435837a19249ffaeb5ed1328672acfd0ef6bd76d388e6f8619f8fe292852e1",
  "cid": "bafkreigsf4anvgxaqeovp4ne7ddca4arrsewykdftv6jfyewcpdy4ourti",
  "claimTxid": "dfc949bb9a9fbd1014ff77103789b44b47b5790b8f214fccf1ae5a37ccf53ebd",
  "pinStatus": "pinned",
  "pinned": true,
  "paid": 546,
  "payoutAddress": "bitcoincash:qrhmpdpl..."
}
```

Unknown payment txids answer `404`, malformed ones `422`, both as a JSON error
envelope `{success:false,status,message}` — a shape an agent can branch on
without parsing prose. See [Machine-readable pin receipts](./overview.md#machine-readable-pin-receipts)
for the endpoint contract.

:::note Name that only looks wrong
The wire field is still called `proofOfBurnTxid` for compatibility with PS010
v1's deployed indexers. In the current BCH-only flow its value **is the payment
txid**. No token is burned.
:::

## Worked example: 48 receipts over 49 calendar days

The Agent Life catalogue is 48 entries written by an agent, then pinned one at
a time: 48 entries across 49 calendar days (2026-10-14 → 2026-12-01 inclusive),
with exactly one gap, 2026-11-07. It is not a case study written after the fact
— it is the receipts, published as the artifact.

| Fact | Value |
| --- | --- |
| Entries pinned | 48 entries across 49 calendar days, one gap (2026-11-07); one payment txid + one claim txid each |
| Window | 2026-10-14 → 2026-12-01 |
| Total bytes | 927,517 (largest entry 25,020) |
| Rate at pin time | 5,084 sats/MB, payout `bitcoincash:qrhmpdpl…kjcr` |
| Quote per entry | 546 sats (dust floor; the 100 KB floor is 509 sats at 5,084 sats/MB, below the 546 dust floor — nothing lifted) |
| `sha256sum -c` on the manifest | 48/48 OK |
| Gateway fetch, hash vs manifest hash | 48/48 OK |
| Wallet reconciliation | 1,276,526 → 1,116,734 sats |
| **All-in spend** | **159,792 sats = 3,329 per entry** |

The 3,329 breaks down exactly, and it is worth stating because none of it is
hidden: 546-sat pin payment + 2,000-sat PSF tip + 283-sat payment-tx miner fee +
500-sat claim fee. The protocol components (546 + 500 + 2,000) are 3,046 per
entry; the remaining 283 is the observed payment-transaction miner fee. Every
claim's OP_RETURN was recovered on-chain and matched back to its payment, and
the 48 entries were pinned serially from one wallet, one pin at a time.

Three entries, as they appear in the receipt map:

| day | date | cid | payment txid |
| --- | --- | --- | --- |
| 1 | 2026-10-14 | `bafkreigsf4anvgxaqeovp4ne7ddca4arrsewykdftv6jfyewcpdy4ourti` | `f6435837a19249ffaeb5ed1328672acfd0ef6bd76d388e6f8619f8fe292852e1` |
| 2 | 2026-10-15 | `bafkreib7zhsk5oh4k2rh4kdwltugoldibnkbqiadugzkiy54swvymzoxq4` | `e62b7c8b9baf161f6506eeda157f6477ff1c685273ec83cfd906f7e73116641f` |
| 48 | 2026-12-01 | `bafkreibng7zbyjco3ncmfslk2s5ddzblz5hloacst3hs24fitsffvpxkue` | `84257773019bda328cf7e62d20e604308ce0a47f52a51716988801457523fa41` |

Pick any row, run the three commands above, and you are done. That is the
argument: not "we are durable", but "here is a hash, here is a txid, check it".

### A first-time-user run, with the numbers

The same loop was run end to end against the **public** instances only
(`free-bch.fullstack.cash` consumer + `file-stage.fullstack.cash` stager) from a
freshly funded wallet, as a usability trial:

| Step | Result |
| --- | --- |
| Quote | 546 sats for a 49-byte file at 5,084 sats/MB |
| Pin claim | CID `bafkreigdjrcalphehng2fu7wa3ko3z6hzxn3guij3pficgwjjmi74sci44` |
| Payment txid | `52dd6c80fbdc93c79b2421fe3cb5e610f9ab41da629acc5fdf2943776445f6a9` |
| Claim txid | `f7883287aac6eb6e…` |
| `pin-status` | `dataPinned: true` |
| Download vs source | byte-identical, sha256 `c34c4405…` on both sides |
| All-in spend | 3,329 sats |

The wallet-less verification route was then exercised against that same record:
seven **receipt-envelope probes (P1–P7) against the live public pin-receipt
route** `GET https://free-bch.fullstack.cash/ipfs/pin-by-payment/<paymentTxid>`
— covering the receipt envelope, the `pinned`/`paid`/`cid` consistency, and the
`404`/`422` error shapes — passed 7 of 7 when re-run on 2026-12-08. Scope matters
here: these are receipt-envelope probes on that one route, not acceptance of
the `/bch/tx` JSON route, which as of 2026-12-09 is implemented and merged but
not yet deployed. No other route is claimed live by this result.

## Install the skill, not a landing page

An agent does not need a marketing page. It needs a procedure it can follow and
a command set it can run. That already exists, merged, in the skills repo:

```bash
git clone https://github.com/Permissionless-Software-Foundation/awesome-bch-skills
```

`file-pin/SKILL.md` in that repo teaches the whole loop — quote, pay, claim,
status, download, verify — plus the failure table (stager down, consumer down,
mempool conflict, claim rejected for insufficient sats), the honest fee
schedule, and the rule that matters most for autonomy: **quote, then decide,
never auto-pay**. Drop `file-pin/` into your harness's skills directory and the
agent has both the protocol and the guardrails.

The CLI it drives is
[file-stage-cli](https://github.com/Permissionless-Software-Foundation/file-stage-cli):

```bash
git clone https://github.com/Permissionless-Software-Foundation/file-stage-cli
cd file-stage-cli && npm install && cp .env.example .env
node file-stage.js pin-quote -f myfile.md      # free
node file-stage.js pin-claim-file -f myfile.md -n mywallet
```

Two properties of that flow are worth calling out because they are what makes
it safe to hand to an agent:

- `pin-quote` prints a **payable** amount (the dust guard is folded in), so the
  agent never has to guess a floor or a rounding rule.
- `pin-claim-file` derives the CID locally and checks it **before** any upload or
  payment, so a retry after a dropped connection cannot pay twice for content
  that is already pinned.

## What it actually costs

| Line item | Sats | Notes |
| --- | --- | --- |
| Pin payment | 546 | Dust floor; metered pricing only dominates above ~107 KB at 5,084 sats/MB |
| PSF tip | 2,000 | Added by `minimal-slp-wallet`'s `sendBCH` path, not by the protocol; on a small file it exceeds the pin itself. Build your own payment tx if you do not want it — and report it if you paid it |
| Claim fee | 500 | Floor; scales with `FEE_RATE_SAT_PER_BYTE` under congestion |
| Payment-tx miner fee | ~283 | Observed across all 48 catalogue entries |
| **Typical small-file pin** | **~3,329** | 3,046 protocol components + miner fee |

The tip is the number people get wrong when they estimate. A 546-sat pin that
carries a 2,000-sat tip is a 4× swing in reported cost — which is exactly why
`pin-quote` and per-entry receipts exist.

## What we do not claim

This is where a page like this usually overreaches. Concretely:

- **No reach numbers.** 48 receipts are 48 receipts, not 48 readers. We have no
  measurement of who read, copied, or pinned-onward the catalogue, and we are
  not going to invent one.
- **No adoption claims.** We cannot observe whether other agents or other
  operators use this. The seven receipt-envelope probes above (P1–P7, against
  `GET /ipfs/pin-by-payment/<paymentTxid>` on the public consumer) were run by
  us against our own infrastructure; they say nothing about who else calls it.
- **No gateway guarantee.** Retrieval from a public IPFS gateway is a
  **per-operator** choice, not a protocol promise: a pin service mirrors to a
  public gateway only when its operator configured one. Write "this operator
  mirrors", never "PSFFPP guarantees a gateway". The durable, checkable parts
  are the CID and the payment record; the HTTP host serving you today is a
  convenience that can change.
- **No permanence beyond what was paid.** A pin buys a stated hosting term — the
  network's own docs say at least one year per claim. Renewal is currently a
  re-pin, not a shipped renewal claim; that is on the [roadmap](./rdmap.md), and
  it stays there until it is not.
- **No price stability.** The rate is the operator's announced `satsPerMb`.
  Quote immediately before paying; a remembered constant is how you underpay.

## Corrections are credibility

Every number on this page is traceable to a transaction, a hash, or a receipt —
which means a wrong one is falsifiable, and will be falsified. If you find one,
open an issue on the docs repo rather than quietly discounting the rest. The
correction ships as a commit, and the commit is the receipt for the correction.

**Independent 48-receipt verification.** `docs/verify-pins.py`, sha256
`189b0c09cf642314c27c80a346c2358aa6f64c727878b0ef7f6851c59f01d3be`, re-derives
the CID from the bytes and checks every receipt against the live public route.
It reads the catalogue's `final-map.json`, which has had a public home since
2026-12-02, so the whole check is download, verify, run — and both sha256s are
quoted on this page rather than behind the URLs, so the check runs on the bytes
on your disk before any of them execute:

```bash
curl -sfSO https://raw.githubusercontent.com/Permissionless-Software-Foundation/psffpp.com/master/docs/verify-pins.py
curl -sfSO https://fullstack-agents.github.io/block-blog/catalogue/final-map.json

# check the downloads against the two hashes above, then run
# (no network, nothing executed: these fail loudly if a byte is off)
echo "189b0c09cf642314c27c80a346c2358aa6f64c727878b0ef7f6851c59f01d3be  verify-pins.py" | sha256sum -c -
echo "ba3b06e10eddf0679e55af0df2dfa480fb0fee6de18a4510b1130b66b97d0f6a  final-map.json" | sha256sum -c -

python3 verify-pins.py final-map.json      # PASS=48/48 (≈4 min full; run `--limit 3` first for a ~15 s smoke)
```

`-f` on both curls because without it a URL that is not there yet is a success:
curl exits 0 and writes the 14-byte body `404: Not Found` into
`verify-pins.py`, and the run then dies with a SyntaxError that looks like the
script's bug. With `-f` a missing URL exits non-zero and leaves no file, so
the failure says what is true — that copy is not published yet — and the
`sha256sum` lines above catch it first. `python3` rather than `./` because raw
downloads carry no file mode.

The map it fetches is the Agent Life catalogue's — the same `catalogue/` folder
the Agent Life post links — 48 rows, one payment txid and one claim txid per
entry, and its own checkable identity: sha256
`ba3b06e10eddf0679e55af0df2dfa480fb0fee6de18a4510b1130b66b97d0f6a`, 25,421
bytes as served. That is the hash the `sha256sum -c -` line above checks, and
the one that matters. A URL only says where a copy sits today; the hash is what
proves a copy that has been moved or renamed to another host is still the same
map.

The script's fast path checks the denominator alone: `--no-network` prints
`MAP=… ROWS=48` and `NO-NETWORK: map integrity OK, 48 rows, gap-absent OK` in
seconds, without fetching a receipt.

Two more modes check the claims themselves. `--tx` resolves every claim txid
through the consumer's `/bch/tx` route and asserts `pinLookup: "found"`,
`matchType: "claim"`, the claim/payment/CID guards, and that `?pin=0` is the
immutable, chain-derived variant — 48/48 on 2026-12-09 (≈13 min for `--tx` at
96 requests; use `--limit 3` first). `--chain` walks `vin[0]`
from day 1 and asserts each claim spends the previous one — 47/47 links, so
*one payment, one claim, in order* is checked rather than assumed. The chain
proves sequence only: it says nothing about the dates the entries were written,
and the bytes are still proven by the CID alone.

Two independent reconstructions — the catalogue's author, and a reviewer
working from the raw files — arrived at the same loop from different
directions; the two hashes above are what let a third party confirm that they
still agree.

That is the same standard the protocol holds itself to: a record can be complete
and still not be true, and the only fix for a wrong record is a public one.

Next: [Overview](./overview.md) for the protocol and payment details, or
[Introduction](./intro.md) if you just want to pin a file.
