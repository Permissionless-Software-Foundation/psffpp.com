---
sidebar_position: 2
---

# Overview

This PSFFPP system is built on top of the [Cash Stack](https://cashstack.info). The first implementation uses the Bitcoin Cash (BCH) blockchain, but there may be future implementations on other blockchains. There are two 'halves' to the PSFFPP system.

- The **User Interface** is on the left side of the diagram below. It's takes files from the user, makes the file available to the IPFS network for pinning, and generates a [Pin Claim](https://github.com/Permissionless-Software-Foundation/specifications/blob/master/ps008-claims.md) on the blockchain or each file.

- The **File Pinning Service** is on the right side of the diagram below. There are many instances (nodes) of the service on the internet, and they all work together to redundantly store the file and make it available for download. Each node detects new [Pin Claims](https://github.com/Permissionless-Software-Foundation/specifications/blob/master/ps010-file-pinning-protocol.md#pin-claim) added to the blockchain, downloads the file over IPFS, and pins the file to their local node.

![PSFFPP blockchain interface](/img/blockchain-interface.png)

## Payment

The native currency of the PSFFPP is Bitcoin Cash (BCH). Pins are paid in satoshis; there is no token to buy and no token burn.

In order to use the User Interface at [explorer.psffpp.com](https://explorer.psffpp.com), you will need to load the wallet with a few cents of BCH. That is enough for pinning several megabytes worth of data.

Each pin service publishes its price at `GET /ipfs/payment-address`, which returns the BCH payout address and the rate in satoshis per megabyte (`satsPerMb`). To pin a file, the client:

1. Reads `{ address, satsPerMb }` from the pin service.
2. Quotes the cost: `max(ceil(fileSizeBytes / 1e6 * satsPerMb), 4000)`. The second term is the flat 4,000-sat minimum payment, so a quote is never below 4,000 satoshis. It replaced the old 100 KB minimum charge and the BCH dust bound (4,000 > 546).
3. Sends that many satoshis to `address` in an ordinary BCH transaction.
4. Publishes a Pin Claim whose second field is the payment transaction id (`paymentTxid`).

The Pin Claim format is unchanged from PS010; only the payment it points at has changed. The pin service validates that the payment paid the current payout address and at least the quoted amount.

Files over 100MB in size will be rejected by the network. Files of any size less than 100MB can be uploaded, and every pin carries a flat 4,000-sat minimum payment. For example, if a file of 20KB is uploaded, the payment required is 4,000 sats. At the Gen-7 rate of 5,700 sats/MB the metered charge only exceeds that minimum above 701,754 bytes (and above 786,782 bytes at 5,084 sats/MB).

## User Interface

There is a growing list of user interfaces:

- [explorer.psffpp.com](https://explorer.psffpp.com) is analogous to a block explorer. It allows users to browse the files pinned on the decentralized network. It also has a web interface for uploading files and generating a Pin Claim.

- [TokenTiger.com](https://tokentiger.com) is an easy to use app for tokenizing data. With a few clicks you can upload an image, PDF, or zip file and generate a token to link the file to the blockchain. The files are hosted on the PSFFPP network.

- [psf-msg-wallet](https://github.com/Permissionless-Software-Foundation/psf-msg-wallet) is a command line interface (**CLI**) for JavaScript developers. It can stage files on the IPFS network and generate Pin Claims, and the source code provides a good example for integrating the PSF File Pinning Protocol into your own applications.


## File Pinning Service

The software that does the file pinning is composed of two pieces of software. This software is run on many redundant servers distributed around the world. They form a mesh network, modeled after the Bitcoin network. Every node on the network independently verifies the BCH payment referenced by a Pin Claim, and pins a copy of the file if the payment is valid.

- [psf-slp-indexer (pin-ipfs branch)](https://github.com/Permissionless-Software-Foundation/psf-slp-indexer/tree/pin-ipfs) is a blockchain indexer that tracks [SLP tokens](https://github.com/simpleledger/slp-specifications/blob/master/slp-token-type-1.md). The [pin-ipfs branch](https://github.com/Permissionless-Software-Foundation/psf-slp-indexer/tree/pin-ipfs) includes additional logic for tracking [Pin Claims](https://github.com/Permissionless-Software-Foundation/specifications/blob/master/ps008-claims.md) used to pin files with the PSFFPP. This indexer requires a direct connection to a full node. When a new Pin Claim is detected, it sends the information to the ipfs-file-pin-service via a web hook.

- [ipfs-file-pin-service](https://github.com/Permissionless-Software-Foundation/ipfs-file-pin-service) is activated by the psf-slp-indexer via webhook, when a new Pin Claim is detected. The software completes these steps for each Pin Claim:
  - It validates the Pin Claim.
  - It downloads the file over IPFS.
  - It validates that the referenced payment paid at least the required satoshis to the service's payout address, proportional to the size of the file.
  - It then pins the file to its local IPFS node.

Both pieces of software are written in node.js JavaScript, and are based on this [ipfs-service-provider boilerplate](https://github.com/Permissionless-Software-Foundation/ipfs-service-provider). Anyone can run these pieces of software on their own computer, in order to get direct access to the collection of files stored on the network.

:::note Legacy (read-only)
PS010 v1 required each node to verify a proof-of-burn (**PoB**) of PSF tokens. That path is retired: current pin services do not accept token-burn claims. The PoB description is kept only as history.
:::

### Machine-readable pin receipts

Every accepted pin has a public, machine-readable receipt. Given a BCH payment txid, one request returns the CID that payment pinned, its pin status, and the amount paid — no wallet and no app required:

```bash
curl -s https://free-bch.fullstack.cash/ipfs/pin-by-payment/<paymentTxid>
```

Or open the same receipt in a browser: `https://explorer.psffpp.com/tx/<paymentTxid>`. Unknown txids answer `404` and malformed txids `422`, both as a JSON error envelope `{success:false,status,message}`.

## More Information

Below is a very early video of the development of the idea. Many things presented in it are outdated.

<iframe width="600" height="400" src="https://www.youtube.com/embed/flaEm4RFzYA" title="PSF File Pin Service - Technical Introduction" frameborder="0" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>
