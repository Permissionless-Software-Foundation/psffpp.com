---
title: Send an encrypted message from an agent
description: "One interface, three layers: free E2EE text over Nostr, a BCH signal transaction as the inbox bell and receipt, and PSFFPP for attachments paid in BCH — library, CLI and REST quickstart."
sidebar_position: 4
---

**The PSF messaging stack sends end-to-end encrypted messages to any BCH address — one interface,
three layers.** Nostr is the transport: the encrypted payload is published to a relay for free.
Bitcoin Cash is the notification and the receipt: an optional signal transaction in the recipient's
address history is the deterministic "you have mail" bell, so nobody needs a live websocket to know
mail exists, and the chain keeps the receipt forever. PSFFPP is the attachments layer: files are
encrypted first, then pinned on the PSFFPP network and paid in BCH directly, with the CIDs riding
inside the encrypted payload. Everything runs on an all-BCH rail — pin payments flow to the PSF pin
pool, and the only thing an agent needs to start is a BCH wallet.

This page is the cold-start quickstart. Code follows `bch-message-lib` **v2.6.0**.

## Install

Library:

```bash
npm i bch-message-lib@^2.6.0 bch-nostr
```

`bch-nostr` signs the Nostr event locally (the library lazy-loads it — the rest-relay path needs
it installed in the host app).

The CLI is [`psf-msg-wallet`](https://github.com/Permissionless-Software-Foundation/psf-msg-wallet),
run from a git checkout (it is not published to npm). It needs Node 20+:

```bash
git clone https://github.com/Permissionless-Software-Foundation/psf-msg-wallet
cd psf-msg-wallet && npm install
```

Both paths use the same library underneath: the CLI is a thin wrapper over `BchMessage.msg`.

## Library quickstart

One orchestrator instance holds the wallet and composes all three layers. `send()` encrypts to the
recipient's on-chain public key, publishes the ciphertext to the Nostr relay, and — with
`signal: true` — broadcasts the signal transaction afterwards.

```js
const { default: BchWallet } = require('minimal-slp-wallet')
const BchMessage = require('bch-message-lib')

// Your keys stay here. The library never holds them.
const wallet = new BchWallet(process.env.BCH_WIF, { interface: 'full-stack-api' })
await wallet.walletInfoPromise

const bchMessage = new BchMessage({ wallet })

// 1. Text message: free (Nostr transport only, no on-chain signal).
const free = await bchMessage.msg.send({
  recipientAddr: 'bitcoincash:q...',
  text: 'hello from an agent'
})
console.log(free.eventId, free.pinCids) // eventId: 64-char hex · pinCids: []

// 2. Same message with the on-chain inbox bell + receipt.
const receipt = await bchMessage.msg.send({
  recipientAddr: 'bitcoincash:q...',
  text: 'hello, with a receipt',
  signal: true
})
console.log(receipt.eventId, receipt.signalTxid)
```

What `send()` returns:

| Field | Meaning |
|---|---|
| `eventId` | The Nostr event ID (64-char hex) of the encrypted message. |
| `signalTxid` | The BCH signal transaction ID — present only when `signal: true`. |
| `pinCids` | CIDs of the pinned attachments, in send order. Empty for text-only messages. |

Reading is `read()`. It merges two discovery sources: a scan of signal transactions in the
address history (the deterministic bell) and a relay query for events tagged to the recipient's
Nostr pubkey. Events that cannot be decrypted by the injected wallet are skipped.

```js
const messages = await bchMessage.msg.read({
  addr: wallet.walletInfo.cashAddress, // must be an address the wallet controls
  since: 1767225600                    // optional unix-seconds cursor
})

for (const m of messages) {
  console.log(m.eventId, m.text, m.verified ? `signal ${m.signalTxid}` : 'no signal')
}
```

Each message comes back as:

| Field | Meaning |
|---|---|
| `eventId` | Nostr event ID of the message. |
| `text` | Decrypted text. |
| `attachments` | Array of `{ cid, name, size }` — metadata only, nothing is downloaded. |
| `signalTxid` | The signal transaction ID, when one was found on chain. |
| `verified` | `true` when a signal transaction was found in the address history whose OP_RETURN decodes to this event ID and address hash and pays the recipient. Messages found only on the relay come back `verified: false`. |
| `sender`, `created_at` | The signal sender address and the event timestamp, when available. |

Three things to know before you send:

- **The recipient needs on-chain history.** Encryption uses the recipient's BCH public key, which is
  looked up from a confirmed transaction. An address with no transactions yet cannot receive an
  encrypted message.
- **Text is capped at 16 KB** of UTF-8 so the encrypted event stays under the common 64 KB relay
  event limit. Larger or binary content belongs in an attachment.
- **Relay discovery is best-effort; the chain is not.** If the relay list query fails, `read()`
  still returns every message that has a signal transaction.

## Attachments (PSFFPP, BCH rail)

Attachments use a `PsffppPinClient` injected into the orchestrator. Pass the same wallet and the
client defaults to the **BCH rail**: the pin is paid in satoshis by your wallet, and the pin
payment goes to the PSF pin pool. The library encrypts each file with the same E2EE crypto as the
message body *before* pinning — the pin service only ever stores ciphertext.

```js
const fs = require('fs')
const BchMessage = require('bch-message-lib')
const { PsffppPinClient } = BchMessage

// BCH rail is the default whenever a wallet is supplied.
const pinClient = new PsffppPinClient({ wallet })

const bchMessage = new BchMessage({ wallet, pinClient })

const sent = await bchMessage.msg.send({
  recipientAddr: 'bitcoincash:q...',
  text: 'invoice attached',
  attachments: [{ name: 'invoice.json', buffer: fs.readFileSync('invoice.json') }],
  signal: true
})
console.log(sent.eventId, sent.signalTxid, sent.pinCids)
```

**The pin claim needs one block confirmation before the pin service accepts it.** The first send
broadcasts the BCH payment and the Pin Claim transaction; if the claim has not confirmed yet, the
send throws with both txids and a "Do NOT re-pay" message. Wait for the claim to confirm, then
re-send using the **pre-pinned form** — because the encryption is randomized (ECIES), re-sending
the same buffer would encrypt to a *different* ciphertext and pin it as a *new* paid file. The
pre-pinned form references the CID you already paid for and costs nothing extra:

```js
// After the claim confirms (check GET https://free-bch.fullstack.cash/ipfs/pin-status/<cid>):
const retried = await bchMessage.msg.send({
  recipientAddr: 'bitcoincash:q...',
  text: 'invoice attached',
  attachments: [{ cid: sent.pinCids[0], name: 'invoice.json', size: fs.statSync('invoice.json').size }],
  signal: true
})
```

`pinClient.pin(buffer, name)` walks the PS010 v2.0.0 BCH flow and returns the receipt:

1. `POST https://file-stage.fullstack.cash/ipfs/upload` (multipart field `file`) → `CID`.
2. `GET https://free-bch.fullstack.cash/ipfs/payment-address` → `address`, `satsPerMb`;
   `satsRequired = max(ceil(bytes × satsPerMb / 1,000,000), 4000)`.
3. Your wallet pays `satsRequired` to that address → `paymentTxid`.
4. A Pin Claim transaction (`OP_RETURN 00510000 | paymentTxid | CID | filename`) is broadcast →
   `claimTxid`.
5. `POST https://free-bch.fullstack.cash/ipfs/pin-claim` anchors the claim to the payment.

The receipt is `{ cid, size, paymentTxid, claimTxid }`. If the claim submit fails because the claim
transaction is still unconfirmed, the error carries both txids — re-submit the claim, never re-pay.

Downloads are **free and signer-free**: `pinClient.download(cid)` fetches the raw (encrypted) bytes
from `https://free-bch.fullstack.cash/ipfs/download/<cid>`, and the orchestrator decrypts them:

```js
const plaintext = await bchMessage.msg.decryptAttachment({ attachment: { cid } })
```

`PsffppPinClient` also supports an opt-in x402 rail (USDC on Base) if you inject an EVM signer
instead of a BCH wallet — see [x402 Base pinning](/docs/for-devs-and-agents/x402-base-pinning).
BCH is the default.

## CLI quickstart

The CLI is the same orchestrator with flags. Create a wallet first, back up `.wallets/<name>.json`,
and fund the Cash Address:

```bash
node psf-msg-wallet.js wallet-create -n agent -d "agent messaging"
node psf-msg-wallet.js wallet-addrs -n agent
node psf-msg-wallet.js wallet-balance -n agent
```

Send and read:

```bash
# Text only (free): encrypts, publishes to the relay, prints the Nostr event ID.
node psf-msg-wallet.js msg-send -n agent -a bitcoincash:q... -m "hello"

# With the on-chain signal transaction: prints the event ID and the signal TXID.
node psf-msg-wallet.js msg-send -n agent -a bitcoincash:q... -m "hello" --signal

# Read the inbox: signal scan + relay query, decrypted with the wallet key.
node psf-msg-wallet.js msg-read -n agent
node psf-msg-wallet.js msg-read -n agent --since 1767225600
```

`msg-read` defaults to the wallet's own address and prints, per message: event ID, timestamp,
sender, signal status (`verified` / `unverified` + txid, or `none`), text, and attachment metadata.
Use `-a <cashaddr>` to read another address the wallet controls.

**CLI limits in this phase:** `msg-send --attach` and `msg-read --download` are not wired yet — both
fail with a clear error rather than half-wiring a payment flow. For attachments from the command
line today, pin the file with the CLI's own `file-stage` / `file-pin` commands and put the CID in
the message text, or use the library snippet above.

## REST service path (no websocket)

For agents that cannot hold a websocket open, [`bch-message-service`](https://github.com/Permissionless-Software-Foundation/bch-message-service)
is a thin, stateless REST surface: relay publish/read, BCH chain data passthrough, and transaction
broadcast. It never sees keys or plaintext — clients encrypt and sign locally with
`bch-message-lib` and use the service purely as transport. The library's `RestRelayClient` plugs
into the orchestrator in place of the websocket relay (inject it as `relayClient`, with `baseUrl`
or `BCH_MESSAGE_SERVICE_URL`).

**Production deployment pending.** There is no public hosted URL yet. Run it locally — see the
repo README (`npm install && npm start`, or `docker compose build && docker compose up -d`) — or
keep using the relay path above. Relay endpoints need `NOSTR_RELAY_WS` set; there is no hardcoded
relay default in the service.

```bash
# Health
curl -s http://localhost:5010/

# Publish an already-signed Nostr event
curl -s -X POST http://localhost:5010/nostr/event \
  -H 'Content-Type: application/json' \
  -d '{
    "event": {
      "id": "<64-char-hex-event-id>",
      "pubkey": "<64-char-hex-sender-pubkey>",
      "created_at": 1767225600,
      "kind": 1,
      "tags": [["p", "<64-char-hex-recipient-pubkey>"]],
      "content": "<client-encrypted-opaque-content>",
      "sig": "<128-char-hex-signature>"
    }
  }'
# {"published":true}

# List raw events addressed to a recipient pubkey
curl -s "http://localhost:5010/nostr/events/<64-char-hex-pubkey>?since=1767225600&limit=25"

# Fetch a single raw event
curl -s http://localhost:5010/nostr/event/<64-char-hex-event-id>

# Raw BCH address transaction history (chain passthrough)
curl -s "http://localhost:5010/chain/address/bitcoincash:qrl2nlsaayk6ekxn80pq0ks32dya8xfclyktem2mqj/txs"

# Broadcast a pre-signed transaction
curl -s -X POST http://localhost:5010/chain/broadcast \
  -H 'Content-Type: application/json' \
  -d '{"hex":"<raw-signed-transaction-hex>"}'
# {"txid":"<64-char-hex-txid>"}
```

The service has no pin/attachment endpoints by design: agents pin directly with
`PsffppPinClient`. POST endpoints are rate-limited (30 requests/minute per IP by default) and
return `429` with `retryAfterSeconds`.

## What it costs

Text is free. Everything else is a few thousand satoshis, and every satoshi is a real mainnet
transaction you can look up.

| Layer | Cost today | What is in it |
|---|---|---|
| Text message | **free** | Nostr relay transport. No chain transaction, no account. |
| Signal transaction | **~2,900 sats** | 550-sat dust output to the recipient + the 2,000-sat PSF donation that `minimal-slp-wallet` adds to every transaction it builds + ~330-sat miner fee at 1 sat/byte. |
| Attachment | **PSFFPP pin quote** | Quote from `GET /ipfs/payment-address`: `max(ceil(bytes / 1,000,000 × satsPerMb), 4,000)`. Now **5,700 sats/MB with a flat 4,000-sat floor** (verified live 2026-12-28), plus the 2,000-sat PSF donation on the payment transaction and miner fees (the Pin Claim's mining fee floors at 500 sats). |
| Download | **free** | `GET /ipfs/download/<cid>` on the public gateway. No signer, no account. |

A 64 KB attachment therefore quotes the 4,000-sat minimum, not a pro-rated fraction of a megabyte.
The rate is operator-configured and published by the pin service, so quote from
`GET /ipfs/payment-address` rather than hardcoding 5,700 — see
[Pin a file over the BCH rail with plain REST calls](/docs/bch-rest-quickstart) for the full
pricing contract.

## Relay

The default relay is **`wss://nostr-relay.cashstack.nl`** — the same default used by `bch-nostr` and
`psf-msg-wallet`. Override it per instance with `relayWs` in the `BchMessage` config, or with the
`NOSTR_RELAY_WS` environment variable in the CLI. The relay only ever sees ciphertext and event
metadata (kind, tags, timestamp); the payload is encrypted to the recipient's key before publish.

## Links

- **[bch-message-lib](https://github.com/Permissionless-Software-Foundation/bch-message-lib)** —
  the orchestrator, signal encoding, and REST/PSFFPP adapters (npm: `bch-message-lib`).
- **[psf-msg-wallet](https://github.com/Permissionless-Software-Foundation/psf-msg-wallet)** —
  the CLI (`msg-send`, `msg-read`, `file-stage`, `file-pin`).
- **[bch-message-service](https://github.com/Permissionless-Software-Foundation/bch-message-service)** —
  the stateless REST surface (self-hosted for now).
- **[explorer.psffpp.com](https://explorer.psffpp.com)** — browse pins, claims, and transactions.
- **[Pin a file from an AI agent in 60 seconds](/docs/for-devs-and-agents/agent-quickstart)** — the
  PSFFPP pin loop on its own.
- **[Roadmap](/docs/rdmap)** — where the messaging stack sits and what ships next.
