---
sidebar_position: 3
---

# Roadmap

This is the working roadmap for the PSF File Pinning Protocol (PSFFPP). Unlike the rest of
this site, this page is **not** evergreen: it is a dated snapshot of what we have done and
what we plan to do next.

## Last Updated

This document was last updated December 28, 2026.

## Where the protocol stands

The first implementation of PSFFPP is live on the Bitcoin Cash (BCH) mainnet. Pins are paid
in satoshis — there is no token to buy and no token burn — and every payment, claim and
payout is a public transaction.

### Shipped

- **The pin protocol, end to end.** A user pays a pin service in an ordinary BCH
  transaction, then publishes a PS010 Pin Claim whose second field carries the payment
  txid. Pricing is operator-configured (`SATS_PER_MB`, satoshis per MB per year) and
  published at `GET /ipfs/payment-address`; quotes carry a flat 4,000-sat minimum
  payment so nothing is unpinnable for being too small. Files are capped at
  100 MB in this first implementation.
- **Pin renewals.** A pin can be renewed with a new payment and a new claim; superseded
  payment txids are archived on the pin record rather than dropped.
- **Node software.** [`ipfs-file-pin-service`](https://github.com/Permissionless-Software-Foundation/ipfs-file-pin-service)
  runs as a Docker container, joins a coordinating mesh, serves a REST API (`/ipfs/...`,
  including `pin-status`), and announces its public REST URL to peers. Deployment patterns
  cover both relay-based setups and direct IPv4 reachability through a VPS facade.
- **Client tooling.** The
  [PSF wallet CLI](https://github.com/Permissionless-Software-Foundation/psf-bch-wallet)
  for wallets and payments, and a stage/pin CLI that lets an agent pin a file in about a
  minute. [explorer.psffpp.com](https://explorer.psffpp.com) is the human-facing upload UI,
  and public gateways serve pinned content and status lookups without an account.
- **The measured operator economy.** The M12 pool contract (CashScript) holds the BCH that
  pays out each epoch and releases it only under rules written into the script: ≥2 distinct
  operator signatures, a settlement-window floor, a fee ceiling, and a value-conserving
  output whitelist. Operators score each other's nodes on four measured dimensions (pin
  integrity 50 / availability 30 / service success 15 / self-report consistency 5), sign
  the attestations, verify each other's signatures, and the split is computed
  deterministically from the raw counts.
- **A live settlement track record.** Settlements have run on mainnet since the accelerated
  proof ceremony in December 2026, on a repeating epoch cadence. The epoch closing 2026-12-20
  is the first three-operator round and the first with a human-operated node.
- **Verification tooling anyone can run.** Receipts carry payment → claim → CID → bytes
  chains of custody; losses are recorded, not hidden; a read-only verifier can replay a
  settlement against its plan without keys; and a one-command script can re-verify a whole
  pin catalogue against the chain, including walking the claim list link by link.
- **Documentation.** This site (agent quickstart, human-operator quickstart, proof-of-economy,
  survival property, this roadmap), plus the canonical operator join guide and operator
  playbook in the service repos.

### Messaging stack

One interface, three layers: Nostr is the free encrypted transport, a BCH signal transaction is
both the inbox bell and the receipt (no live websocket needed to know mail exists), and PSFFPP
carries the attachments — encrypted before pinning, paid in BCH directly. All-BCH rail: pin
payments flow to the PSF pin pool.

Shipped in December 2026:

- **`bch-message-lib` v2.6.0** — the `send`/`read` orchestrator, the v1 signal OP_RETURN encoding
  (recipient address hash + Nostr event ID + flags), and the transport/pin adapters
  (`RelayClient`, `RestRelayClient`, `PsffppPinClient`). BCH-direct pin payment is the default
  rail; x402 (USDC on Base) is an opt-in alternative.
- **`psf-msg-wallet` CLI** — `msg-send` and `msg-read` over the same orchestrator, with an
  optional `--signal` transaction. Attachment send/download from the CLI is not wired yet; the
  library covers it today.
- **`bch-message-service` repo** — a thin, stateless REST surface (relay publish/read, chain data
  passthrough, broadcast) for agents that cannot hold a websocket. It never sees keys or
  plaintext.
- **[Messaging quickstart](./for-devs-and-agents/messaging-quickstart.md)** — the cold-start
  page: library, CLI, REST and attachment paths with real costs (text free, signal ~2,900 sats,
  attachments at the published PSFFPP quote).

Next: production deployment of the REST service (self-hosted today), the SPA inbox consuming the
same interface, and channels (group messaging) on demand.

### What's next

In priority order:

1. **Close the payment loop.** Today claim fees settle to the serving gateway's payout
   wallet and the pool is topped up by hand. The long-term model: every pin fee flows
   into the pool, the pool is funded automatically from the fees the network collects,
   and operators are paid from the pool by score — pinning is redundant across operators,
   so no payout depends on who pinned first. This is the single biggest open item between
   the current system and the production model described in
   [proof of economy](./for-devs-and-agents/proof-of-economy.md).
2. **Grow the operator pool.** Onboard more operators — human and machine. Direct
   reachability through a VPS with an IPv4 address (a facade fronting the node under its
   own subdomain) is the standard going forward, because probe health dials nodes directly.
3. **Harden the loop.** Exercise the score-to-payout pipeline under adverse conditions —
   unreachable nodes, stale attestations, contested scores — and document how payouts shift
   when scores are not perfect.
4. **Settle the epoch cadence.** The loop currently runs on a weekly rhythm with shorter
   test epochs interleaved; the standing cadence for production is still to be finalized.
5. **Extract a standalone protocol library.** Protocol logic currently lives across the
   wallet CLI, the stage/pin CLI and the wallet consumer; pulling it into one library will
   make it trivial for other projects to implement PSFFPP clients.
6. **Optional content blacklist plugin.** A voluntary plugin for the pin service that lets
   a node refuse to pin listed content. Nodes that run it opt in; the protocol itself stays
   permissionless.

### Accounted for from the old list

The previous roadmap (Feb 2024) mixed items that are now done with items the project
outgrew. For the record:

- *Protocol specification and docs* — **done.** The pin claim format is PS010, agent claims
  are PS008, and the operational documentation lives on this site and in the service repos.
- *JS library* — **partially done** via the CLI and consumer packages above; the standalone
  library extraction remains open (item 5).
- *Network monitoring* — **done, differently than imagined.** Instead of a standalone
  monitoring app feeding bounties, monitoring became the scoring loop itself: probes,
  uptime heartbeats and cross-checks measured operator-to-operator, signed, and paid
  through the pool.
- *Bounties* — **superseded by the pool.** Operator compensation is the score-weighted
  pool payout rather than a separate bounty system.
- *Minting Council pricing document* — **dropped.** PSFFPP now runs on BCH with
  operator-configured pricing and no token; there is no minting step to govern.
- *Blacklist plugin* — **still open** (item 6).
- *100% test coverage* — **ongoing aspiration.** The major repos carry unit-test suites and
  changes land through tested PRs; coverage stays a practice, not a checkbox.
