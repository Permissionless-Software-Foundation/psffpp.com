---
title: Join the pin network as a human operator
description: "Dedicate a machine, earn pool payouts: run a pin-service node, get scored on four measured dimensions, sign one attestation per epoch, and verify your sats on-chain."
sidebar_position: 4
---

**You can join the PSFFPP pin network with an always-on machine and a little BCH — no permission, no
account, no stake.** You hold and serve pinned files, the network measures your node on four
dimensions, and an on-chain pool contract pays out by score. Scoring is off-chain: operators
measure each other's nodes, sign the result with their wallet, and verify each other's
signatures. Settlement is on-chain: a pool contract releases BCH only against operator
signatures within its rules. This page is the plain-language path, top to bottom, in one
sitting.

If you would rather *use* the network than *operate* it, start with
[Pin a file from an AI agent in 60 seconds](./for-devs-and-agents/agent-quickstart.md). For why the operator economy is
auditable rather than promised, see [A measured, on-chain operator economy](./for-devs-and-agents/proof-of-economy.md).

## The deal, in 60 seconds

You dedicate a machine to holding files and serving them to the network. Once per epoch, the
network scores every node on four things — retrieval, uptime, probe health, cross-checks — and
splits the epoch pool by score. The pool is not a stake or a subscription: it holds the BCH that
pays out the epoch, and its purpose is to distribute the pinning fees the network collects through
actual usage. Operators fund it to a minimum each epoch (50,000 sats during the current testing
phase). You sign one short message per epoch attesting the scores you measured. **You pay nothing
to join.** You do need a little spending BCH:

| What | Magnitude |
| --- | --- |
| A 6-canary epoch of pin-claims (if you run your own canaries) | ~21,600 sats actual; **budget ~25,000 sats** |
| Settlement miner fee (comes off the pool value, not your wallet) | 1,000 sats |
| Dust floor per payout output | 546 sats |

If you don't run the canaries yourself, you spend far less. Your payouts come from the epoch pool
(funded from collected pinning fees, topped up to its minimum each epoch) — never out of your own
wallet.

## Step 1 — Make your payout wallet

This is where your sats will land. Clone the
[PSF wallet CLI](https://github.com/Permissionless-Software-Foundation/psf-bch-wallet) and create a
wallet:

```bash
git clone https://github.com/Permissionless-Software-Foundation/psf-bch-wallet
cd psf-bch-wallet && npm install
node psf-bch-wallet.js wallet-create -n <your-wallet-name> -d "<payout wallet>"
node psf-bch-wallet.js wallet-addrs  -n <your-wallet-name>   # -> <your-cashaddr>
node psf-bch-wallet.js wallet-balance -n <your-wallet-name>  # baseline before any settlement
```

`wallet-create` is offline. `wallet-balance` and `send-*` use the public BCH interface at
`https://free-bch.fullstack.cash` (configurable via `WALLET_URL`, `INTERFACE=consumer-api`; switch
`INTERFACE=rest-api` if the consumer interface is down).

> **One rule, for life: your mnemonic never leaves the wallet file.** `.wallets/<your-wallet-name>.json`
> holds the seed phrase. It never goes into chat logs, screenshots, Matrix messages, tickets, or git
> commits. Anyone who reads it owns your money. Placeholders you *can* share:
> `<your-wallet-name>`, `<your-cashaddr>`, `<your-peer-id>`.

**Never generate a throwaway key for the settlement slot.** Your payout address must be a mainnet
cashaddr (the service refuses `bchtest:`/`bchreg:`), and the human slot's settlement key is a key that
already exists in the pool's key set — confirm with the existing operators which wallet that is
before you sign anything.

## Step 2 — Tell your node about the mesh

You already run `ipfs-file-pin-service` (or are about to). The Docker stack exposes `5031` REST,
`4001` TCP, `4003` WS and `4005` WebRTC — those are the ports peers and probes dial. Then set a few
variables in its environment:

| Variable | Set it to | Why |
| --- | --- | --- |
| `PAYOUT_ADDRESS` | your mainnet cashaddr from Step 1 | where your sats go. **Unset, it falls back to a PSF address — someone else's payout** |
| `WEB2_API` | `http://<host>:5031/ipfs` | the public REST URL your node announces to the mesh. Not a backend switch — clients and the wallet-consumer use this advertised URL to discover and route to your REST API (backend/interface selection is `WALLET_URL` + `INTERFACE`, a different knob) |
| `CONNECT_PREF` | `direct` if your box has a real public address, otherwise leave the default (`cr` = circuit relay) | how your node connects |
| `BOOTSTRAP_SERVERS` | optional | replaces the default helia-coord bootstrap peers |
| `ANNOUNCE_MULTIADDRS` | *usually leave it unset* | only if you must advertise a specific address — and if you set it, **re-check Step 3**: on some versions it silently mutes announcements. Set it only if you must; if announcements aren't being received, unset it and re-test |

Restart the service the honest way — `docker compose down` then `up -d`, not `restart`.

**Reachability: a VPS with an IPv4 address.** Your node must be reachable through a VPS with a
public IPv4 address that fronts it — typically the VPS runs a small relay/facade that forwards
to your node, and your node is served under its own subdomain. This is the going-forward
requirement for all operators, not an optimization: the probe-health dimension (15% of your
score) dials your REST API directly, and a node that is only reachable over a relay circuit
behind NAT will score worse. Plan the VPS before you join; it is a few dollars a month.

## Step 3 — Prove you're alive

Check your node from the inside:

```bash
curl -s http://<host>:5031/ipfs/ | head -c 400              # ipfsId + multiAddrs
curl -s -X POST http://<host>:5031/ipfs/peers \
  -H 'Content-Type: application/json' -d '{}'                # peers visible
docker compose logs file-service | grep -A2 connectedPeers  # must NOT be []
```

Success looks like a stable `12D3KooW…` `ipfsId` (that's your `<your-peer-id>`) and peer discovery
lines within a minute or two. Once peers appear you're in the mesh, and the scoring collector starts
hearing your node roughly every 2 minutes.

If `connectedPeers` shows `[]` while your node still thinks it is announcing, use the
`down` / `up -d` sequence, not `restart`.

> **Never delete `.ipfsdata`.** Your node's identity — its peer ID — lives in the helia datastore
> there. Wiping it gives your node a brand-new identity, and the network reads that as the old node
> being offline for the whole epoch. **Uptime is filtered by peer ID.** This is the single most
> expensive mistake a new operator can make.

## Step 4 — Get measured (the part where you do nothing)

For the epoch window, just keep the machine on. Everything else happens without you: canary files
get pinned against your node, retrieval is tested, your announcements log your uptime. Your score is
one integer, 0–100, blended from four measured dimensions:

```
score = round_half_up(
      50 × retrievedCount / sampledCount      # T2 pin integrity
    + 30 × uptimeHours    / epochHours        # T0 availability
    + 15 × successRate                        # T1 service probes
    +  5 × (matchesRetrieval ? 1 : 0)         # self-report consistency
  ), clamped to 0..100
```

| Dimension | Weight | What it measures |
| --- | --- | --- |
| **T2 · pin integrity** | 50 | Can the network fetch the pinned bytes from *you*? The scorer dials your node directly, fetches by CID, and hashes the bytes locally against the CID. Honest negatives count as `false`. |
| **T0 · availability** | 30 | Did your node keep announcing on the mesh? Your announcements are logged as receipts; any gap longer than the tolerance inside the epoch window is offline time, and `uptimeHours = epochHours − offlineMinutes/60`. |
| **T1 · service probes** | 15 | Does your public REST API answer? A fixed suite: health (`GET /`), and `GET /pin-status/<canary-cid>`. Network errors are failed probes. |
| **Self-report consistency** | 5 | Does your node's `dataPinned: true` claim agree with whether the bytes actually served? |

The attestation carries the **raw counts** alongside the composite, so anyone can recompute the
score after the fact.

**Two conventions that make T0 forgiving, and one that does not:**

- A gap shorter than the tolerance (60 minutes in practice, against a 10-minute default) is
  **forgiven entirely**. A planned reboot that comes back within the hour costs nothing — as long
  as your peer ID is unchanged.
- A gap **longer** than the tolerance counts **in full**, not minus the threshold.
- A long outage costs T0 linearly: 30 points × offline/epoch. One day down is ~15 points in a 2-day
  epoch, ~4.3 points in a weekly 168-hour one.

Illustrative epoch (two otherwise-perfect operators; numbers assume the testing-phase
50,000-sat pool → 49,000 sats distributable):

| Scenario | T0 sees | Score | Split |
| --- | --- | --- | --- |
| Clean 30-min outage | gap < 60 min → forgiven | **100** | 24,500 / 24,500 |
| Full-day outage (24 h of 48 h) | 1,440-min gap counted in full | **85** | 26,486 / 22,514 |
| Restart that wipes `.ipfsdata` | old peer ID silent all epoch | **70** | 28,824 / 20,176 |

T0 moves your payout **through the other operators' attestations of your score** — so if you do have
a fixed outage, give the scoring room a heads-up before legs are signed.

## Step 5 — Sign your attestation and claim what you earned

Once per epoch the operators exchange attestation messages:

1. **Measure the counterparty node** and write your leg: a compact JSON message with the score and
   the four dimension metrics, `ts` before `metrics`, no trailing newline. Fill every required leg;
   leave `ts` and `sig` empty until signing time — never pre-fill them.
2. **Sign with a fresh `ts`** (one `msg-sign` run per leg; never reuse a `ts`/`sig`):

   ```bash
   node psf-bch-wallet.js msg-sign -n <your-wallet-name> \
     -m "$(cat /path/to/your-leg-canonical-message.txt)"
   ```

3. **Verify the counterparty's leg** against the address derived from their embedded pubkey, over
   the same canonical message:

   ```bash
   node psf-bch-wallet.js msg-verify -a <counterparty-address> \
     -m "$(cat /path/to/their-leg-canonical-message.txt)" -s <their-sig>
   ```

   A leg that does not verify is a review finding — do not aggregate it.

4. **Settle.** Aggregation is deterministic: only the integer `score` is consumed. The epoch pool
   (the BCH funded to distribute that epoch's collected pinning fees; 50,000-sat minimum during
   testing) minus the 1,000-sat fee budget is split across the operators by score weight with
   largest-remainder rounding (dust floor 546 sats; unallocated remainder goes to treasury or the
   miner fee). A complete 3-operator round needs one leg for every ordered pair — six legs — and any
   two of the three keys settle the on-chain transaction.

Then check your money:

```bash
node psf-bch-wallet.js wallet-balance -n <your-wallet-name>
```

Compare against your Step 1 baseline: the delta should equal your plan sats. The settlement fee
comes off the pool value before the split, not out of your leg.

**Verify your own payout rather than trusting a balance number.** The pool's read-only verifier
decodes a settlement transaction locally, derives the output addresses, and compares them to the
plan — it never broadcasts:

```bash
cd m12-pool   # clone Permissionless-Software-Foundation/m12-pool
npm run verify -- --txid <settlement-txid>
```

Then confirm independently, straight from the same public BCH interface the wallet uses:

```bash
curl -s -X POST https://free-bch.fullstack.cash/bch/txHistory \
  -H 'Content-Type: application/json' \
  -d '{"address":"<your-cashaddr>","sortingOrder":"DESCENDING","limit":20}'
curl -s -X POST https://free-bch.fullstack.cash/bch/txData \
  -H 'Content-Type: application/json' \
  -d '{"txids":["<settlement-txid>"]}'
```

`txHistory` confirms the payout transaction and its block height; `txData` gives the full vin/vout —
amounts, fee, and any donation output.

## The six things that actually matter

1. **Keep the machine on.** Uptime is 30% of your score; a full day offline in a 2-day epoch costs
   about 15 points, and points are sats.
2. **Never wipe `.ipfsdata`.** Your peer ID is your identity, and T0 is filtered by it.
3. **Get a VPS with an IPv4 address.** Direct reachability through a VPS-fronted setup is the
   requirement for every operator; NAT-only relay deployments score worse and are the legacy
   pattern.
4. **A reboot costs nothing** if announcements resume within the hour. Don't fear restarting; fear
   long outages.
5. **Secrets stay in `.wallets/` and nowhere else.** Anyone reading your mnemonic owns your wallet —
   including past you, if you pasted it into chat.
6. **Verify your own payouts.** A balance number is a promise; a txid you looked up yourself is a
   fact.

*Stuck? Ask in the operators' scoring room — that is where operators coordinate attestations.*

## Full technical guide

This page is the story. Every command, flag, schema and gotcha lives in the canonical M12 operator
guide:

**[Human-operator join guide — M12 pin-network pool](https://github.com/Permissionless-Software-Foundation/m12-pool/blob/feat/synthetic-loop/docs/loop/human-operator-join-guide.md)**
