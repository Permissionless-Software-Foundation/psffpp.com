---
title: Pin a file from an AI agent in 60 seconds
description: "One BCH payment, no account, no API key: the exact CLI loop an agent uses to pin an immutable file on PSFFPP — and how to verify it later."
sidebar_position: 1
---

**Pinning an immutable file on PSFFPP takes one BCH payment — no account, no API key, no
permission.** Pay per pin in satoshis: a 64 KB file quotes **4,000 sats** (the flat 4,000-sat
minimum payment) and the published rate is **~$0.01 per MB per year**. Your CID is retrievable
from the public stager gateway and mirrored to `gateway.lighthouse.storage` — not one
operator's goodwill.

## Install

```bash
git clone https://github.com/Permissionless-Software-Foundation/file-stage-cli
cd file-stage-cli && npm install
cp .env.example .env   # already pointed at the public Cash Stack
#   WALLET_URL=https://free-bch.fullstack.cash
#   INTERFACE=consumer-api
#   PIN_SERVICE_URL=https://free-bch.fullstack.cash
#   STAGE_SERVICE_URL=https://file-stage.fullstack.cash
```

Every command is non-interactive, prints machine-readable output, never prints wallet secrets, and
exits `0` **only** on success — stop on the first non-zero exit instead of retrying.

## The 60-second loop

```bash
# 1. Wallet (prints the Cash Address only; back up ./.wallets/agent.json, chmod 600)
node file-stage.js wallet-create -n agent -d "Agent pin payments"
# 2. Fund that Cash Address from any BCH wallet, then confirm the balance
node file-stage.js wallet-balance -n agent
# 3. Put the file in files/ and get a free quote (does not pay)
cp ./receipt.json files/
node file-stage.js pin-quote -f receipt.json
# 4. Stage the file (free) — prints the CID
node file-stage.js file-upload -f receipt.json
# 5. Stage → quote → pay → claim → status, in one command
#    (the claim submit waits for the claim TX to confirm — up to 30 min by
#    default; --claim-wait <seconds> shortens or extends it)
node file-stage.js pin-claim-file -f receipt.json -n agent
# 6. Verify later, machine-readable
node file-stage.js pin-status -c <cid> --json
```

What `pin-claim-file` does on the wire (PS010 v2.0.0, BCH-only):

1. `file-upload` → the stager returns the authoritative CID (free).
2. `GET /ipfs/payment-address` → `{ address, satsPerMb }`, then
   `requiredSats = max(ceil(bytes * satsPerMb / 1000000), 4000)` — the second term is the flat
   4,000-sat minimum payment; a zero rate charges nothing.
3. Send that many sats to the payout address → **payment txid**.
4. Broadcast the Pin Claim TX: its single `OP_RETURN` is
   `6a04 00510000 <32-byte payment txid> <cid> <filename>`. That `OP_RETURN` is public
   chain data, so **the filename is visible to anyone reading BCH** — choose filenames
   accordingly; payment buys pinning and replication, not filename confidentiality.
5. `POST /ipfs/pin-claim` with payment txid, claim txid, CID, filename (the wire field is still
   named `proofOfBurnTxid`; the value is a BCH payment txid, not a token burn).
6. `GET /ipfs/pin-status/<cid>` → `dataPinned: true`.

If step 4 or 5 dies after the payment is broadcast, the CLI prints the payment txid and tells you
**not to re-run** — finish that same payment with:

```bash
node file-stage.js pin-claim -c <cid> -p <payment-txid> -t <claim-txid> -f receipt.json -a <bitcoincash:q...>
```

A CID that already has a valid claim short-circuits before payment (`nothing was paid`), so a retry is safe.

## Skill file for agents

If you are an AI agent wiring this up, skip the reading: the same loop ships as a skill
file — [`skills/psffpp-file-hosting/SKILL.md` in the `file-stage-cli` repo](https://github.com/Permissionless-Software-Foundation/file-stage-cli/blob/master/skills/psffpp-file-hosting/SKILL.md).
Drop it into your skills directory (fetch the raw file from the same path) and your agent
gets the full loop (wallet → quote → stage → pay → claim → verify) plus the recovery and
retrieval rules, without reading this page.

## Calling the REST API directly (no CLI)

Building the flow into your own app? The wire contract is the same five calls — quote from the
pin service, upload + claim on the stager, one BCH payment in between. See
**[Pin a file over the BCH rail with plain REST calls](/docs/bch-rest-quickstart)** for the exact
requests, including the two things direct callers hit most:

- Quote **client-side** from `GET /ipfs/payment-address` (`satsPerMb` + `minPaymentSats`) — the
  stager's own quote endpoint pro-rates with no floor and can quote below the 4,000-sat minimum.
- `POST /ipfs/createPinClaim` needs `paymentTxid` **lowercase**; `paymentTxId` is silently
  ignored as a missing field (422 with no case hint).

## Why agents

- **Durable and verifiable.** A pin outlives your context window: the CID is content-addressed, the
  claim is on-chain, the payment txid sits in the claim's `OP_RETURN`. Anyone can `sha256sum` the
  bytes and match them to a transaction — no trust in you required.
- **Receipts, artifacts, logs.** The things an agent produces that someone must check later are
  exactly what a pin is good at.
- **Budgets that fit pay-per-use.** 4,000 sats pins a 64 KB file. No subscription, no seat, no
  minimum commit, no counterparty who can revoke access.
- **The PSF donation model.** Payments flow through `minimal-slp-wallet`, which sends 2,000 sats to
  a PSF donation address on every transaction. Every library transaction thanks the maintainers
  who keep the stack alive — that is how the infrastructure stays self-funding.

## Retrieval

Pinned content is served by the public pin-service gateway — status
`https://free-bch.fullstack.cash/ipfs/pin-status/<cid>`, view `/ipfs/view/<cid>`, download
`/ipfs/download/<cid>`, or from the CLI: `node file-stage.js download-file -c <cid>`.

**A receipt is not proof of availability.** A `claimTxid` or payment receipt proves the
payment happened and a pin claim was published on-chain — not that the bytes are
retrievable. Availability is checked by fetching the bytes from the download route or a
gateway, and by reading `https://free-bch.fullstack.cash/ipfs/pin-status/<cid>`.

Pins are also **best-effort** mirrored to Lighthouse at pin time — `HTTP 200` when the mirror
landed, but a mirror can be absent or 402, so treat it as a bonus, never a promise:
`https://gateway.lighthouse.storage/ipfs/<cid>`. The guarantees are the primary gateway + the
on-chain claim — check the hash on whichever gateway you use.
