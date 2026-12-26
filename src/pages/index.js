import React from 'react';
import clsx from 'clsx';
import Link from '@docusaurus/Link';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import Layout from '@theme/Layout';
import Heading from '@theme/Heading';
import styles from './index.module.css';

/* ------------------------------------------------------------------ */
/* Above the fold: dark hero — giant headline, one-line value prop,   */
/* CTAs, and the protocol diagram in a big rounded card (vexl-style). */
/* ------------------------------------------------------------------ */

function Hero() {
  const {siteConfig} = useDocusaurusContext();
  return (
    <header className={styles.hero}>
      <div className={clsx('container', styles.heroInner)}>
        <div className={styles.heroText}>
          <h1 className={styles.heroTitle}>
            Host files.
            <br />
            Pay in BCH.
            <br />
            Keep the receipt.
          </h1>
          <p className={styles.heroSub}>
            PSFFPP is a permissionless file-hosting protocol: upload your
            file, pay with Bitcoin Cash, and receive a receipt anchored on
            the BCH blockchain. No account. No API key. No KYC.
          </p>
          <div className={styles.heroCtas}>
            <a
              className={clsx(styles.buttonPrimary, styles.button)}
              href="https://explorer.psffpp.com/pin-claim">
              Host a File
            </a>
            <Link
              className={clsx(styles.buttonGhost, styles.button)}
              to="/docs/for-devs-and-agents/agent-quickstart">
              AI Agents
            </Link>
            <Link
              className={clsx(styles.buttonGhost, styles.button)}
              to="/docs/intro">
              Read the docs
            </Link>
          </div>
        </div>
        <div className={styles.heroVisualWrap}>
          <div className={styles.heroVisualCard}>
            <img
              src="/img/blockchain-interface.png"
              alt="PSFFPP architecture: files flow from wallets through IPFS stagers into the pin network, with pin claims recorded on the Bitcoin Cash blockchain"
              className={styles.heroVisualImg}
              loading="eager"
            />
            <p className={styles.heroVisualCaption}>
              The whole protocol in one picture —{' '}
              <Link to="/docs/overview">see how the pieces fit</Link>
            </p>
          </div>
        </div>
      </div>
    </header>
  );
}

/* ------------------------------------------------------------------ */
/* Below the fold: "How it works" — four numbered cards with pastel   */
/* visuals, like vexl's step cards.                                   */
/* ------------------------------------------------------------------ */

const STEPS = [
  {
    number: '1.',
    title: 'Upload your file',
    visual: 'POST /ipfs/upload',
    theme: styles.cardMint,
    body: 'Send us your file — upload is free.',
  },
  {
    number: '2.',
    title: 'Get a quote',
    visual: 'GET /ipfs/payment-address',
    theme: styles.cardPink,
    body: 'The network quotes an exact price in satoshis for your file.',
  },
  {
    number: '3.',
    title: 'Pay once',
    visual: 'send BCH →',
    theme: styles.cardGold,
    body: 'One Bitcoin Cash transaction from any wallet. No account, no card.',
  },
  {
    number: '4.',
    title: 'Keep the receipt',
    visual: 'POST /ipfs/createPinClaim',
    theme: styles.cardSlate,
    body: 'A receipt anchored on the BCH blockchain proves your file stays hosted — verifiable by anyone, forever.',
  },
];

function HowItWorks() {
  return (
    <section className={styles.section}>
      <div className="container">
        <Heading as="h2" className={styles.giantHeading}>
          How it works
        </Heading>
        <div className={styles.stepGrid}>
          {STEPS.map((step) => (
            <div key={step.number} className={clsx(styles.stepCard, step.theme)}>
              <div className={styles.stepVisual}>
                <code className={styles.stepCode}>{step.visual}</code>
              </div>
              <div className={styles.stepCaption}>
                <span className={styles.stepNumber}>{step.number}</span>
                <h3 className={styles.stepTitle}>{step.title}</h3>
                <p className={styles.stepBody}>{step.body}</p>
              </div>
            </div>
          ))}
        </div>
        <p className={styles.stepFootnote}>
          Verify any file later with one GET request —{' '}
          <Link to="/docs/bch-rest-quickstart">see the five REST calls →</Link>
        </p>
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ */
/* Three ways in: one card per audience, each linking to its          */
/* quickstart.                                                        */
/* ------------------------------------------------------------------ */

function Audiences() {
  return (
    <section className={clsx(styles.section, styles.sectionAlt)}>
      <div className="container">
        <Heading as="h2" className={styles.giantHeading}>
          Three ways in
        </Heading>
        <div className={styles.pathGrid}>
          <div className={clsx(styles.pathCard, styles.pathCardLight)}>
            <span className={styles.pathLabel}>For humans</span>
            <h3 className={styles.pathTitle}>Host a file in your browser</h3>
            <p className={styles.pathBody}>
              The PSFFPP explorer walks you through it: upload a file, pay the
              satoshi price, publish the pin claim. The most human-friendly
              way to pay for file hosting — no code, no account.
            </p>
            <a
              className={styles.pathLink}
              href="https://explorer.psffpp.com/pin-claim">
              Host a file on the explorer →
            </a>
          </div>
          <div className={clsx(styles.pathCard, styles.pathCardPink)}>
            <span className={styles.pathLabel}>For agents</span>
            <h3 className={styles.pathTitle}>Let your agent do it</h3>
            <p className={styles.pathBody}>
              The <code>file-stage-cli</code> is built for AI agents: a
              one-command loop with receipts built in — or pay in USDC on Base
              with x402, no BCH wallet needed.
            </p>
            <Link
              className={styles.pathLink}
              to="/docs/for-devs-and-agents/agent-quickstart">
              Pin a file in 60 seconds →
            </Link>
          </div>
          <div className={clsx(styles.pathCard, styles.pathCardDark)}>
            <span className={styles.pathLabel}>For node operators</span>
            <h3 className={styles.pathTitle}>Run a node</h3>
            <p className={styles.pathBody}>
              Dedicate an always-on machine, hold pinned files, and earn pool
              payouts measured on four dimensions — with AI agents doing the
              heavy lifting.
            </p>
            <Link
              className={styles.pathLink}
              to="/docs/human-operator-quickstart">
              Join the pin network →
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ */
/* "No accounts needed." — the vexl "No KYC" comparison pattern:      */
/* what typical hosting asks for vs what PSFFPP asks for.             */
/* ------------------------------------------------------------------ */

function Comparison() {
  return (
    <section className={styles.section}>
      <div className="container">
        <Heading as="h2" className={clsx(styles.giantHeading, styles.giantCenter)}>
          No accounts needed.
        </Heading>
        <div className={styles.compareGrid}>
          <div className={styles.compareCardDark}>
            <h3 className={styles.compareTitle}>Typical file hosting:</h3>
            <ul className={styles.compareList}>
              <li>Sign-up form</li>
              <li>E-mail verification</li>
              <li>API keys</li>
              <li>Credit card</li>
              <li>KYC</li>
              <li>Monthly contract</li>
            </ul>
          </div>
          <div className={styles.compareCardLight}>
            <h3 className={styles.compareTitle}>PSFFPP:</h3>
            <ul className={styles.compareList}>
              <li>One file</li>
              <li>One BCH Payment</li>
              <li>One receipt on-chain</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ */
/* Open source panel — dark rounded panel with a pill CTA and a       */
/* speech-bubble quote.                                               */
/* ------------------------------------------------------------------ */

function OpenSource() {
  return (
    <section className={styles.section}>
      <div className="container">
        <div className={styles.ossPanel}>
          <div className={styles.ossLeft}>
            <Heading as="h2" className={styles.ossHeading}>
              Fully open source
            </Heading>
            <a
              className={clsx(styles.buttonPrimary, styles.button)}
              href="https://github.com/Permissionless-Software-Foundation"
              target="_blank"
              rel="noopener noreferrer">
              GitHub
            </a>
          </div>
          <div className={styles.ossRight}>
            <blockquote className={styles.ossBubble}>
              Everything is public: the hosting service, the network software,
              the explorer, and this site. Anyone can audit the code — or
              verify a receipt on the blockchain themselves.
            </blockquote>
          </div>
        </div>
      </div>
    </section>
  );
}

/* ------------------------------------------------------------------ */
/* Closing manifesto + final CTA card.                                */
/* ------------------------------------------------------------------ */

function Manifesto() {
  return (
    <section className={clsx(styles.section, styles.sectionLast)}>
      <div className="container">
        <Heading as="h2" className={styles.manifestoHeading}>
          Receipts that outlive the server.
        </Heading>
        <p className={styles.manifestoSub}>
          Your receipt is anchored on the Bitcoin Cash blockchain. If a
          hosting company disappears, your receipt — and the public record of
          your payment — survives. That is why we call them receipts, not
          promises.
        </p>
        <div className={styles.finalCard}>
          <div>
            <h3 className={styles.finalTitle}>PSFFPP is live today.</h3>
            <p className={styles.finalBody}>
              Pin your first file in about a minute.
            </p>
          </div>
          <div className={styles.finalActions}>
            <a
              className={clsx(styles.buttonPrimary, styles.button)}
              href="https://explorer.psffpp.com/pin-claim">
              Host a file
            </a>
            <div className={styles.finalLinks}>
              <Link to="/docs/bch-rest-quickstart">For humans</Link>
              <span>·</span>
              <Link to="/docs/for-devs-and-agents/agent-quickstart">
                For agents
              </Link>
              <span>·</span>
              <Link to="/docs/human-operator-quickstart">Run a node</Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default function Home() {
  const {siteConfig} = useDocusaurusContext();
  return (
    <Layout
      title="PSFFPP — host your files, pay with Bitcoin Cash, keep the receipt"
      description="Host your files on a decentralized network. Pay with Bitcoin Cash and receive a receipt anchored on the BCH blockchain. No account, no API key, no KYC — for humans, AI agents, and node operators.">
      <main className={styles.homePage}>
        <Hero />
        <HowItWorks />
        <Audiences />
        <Comparison />
        <OpenSource />
        <Manifesto />
      </main>
    </Layout>
  );
}
