# Licensing

**Draft. Have a lawyer review [LICENSE](../LICENSE) before you sell anything under it.**

## How someone gets a license

1. They write to [CONTACT - TO BE COMPLETED] with the name of the person or company to be licensed.
2. The Licensor replies with a quote: $250 divided by the current [Coinbase SOL-USD spot price](https://api.coinbase.com/v2/prices/SOL-USD/spot), with the time of the quote.
3. They send that amount of SOL to `138nU4rsn45XxCLmZdp2MDjhhEY446j7fZCMBhVg4FE5` and reply with the transaction signature.
4. The Licensor checks the transaction and sends a written License Confirmation. The license starts then, not at payment.

Nobody should ever share a private key or seed phrase. This project never asks for one.

The address format was checked with `scripts/check_solana_address.py` (32 bytes, valid base58). That does not show who controls the wallet. Send a small test payment before you publish it.

## What a license cannot do

A license is a legal document, not a lock. While this repository is public, anyone can read the code, and GitHub's terms let other GitHub users view and fork it. If you want to control access, make the repository private and invite licensees. This project has no telemetry, wallet access or kill code, and should not get any.

## Still to be filled in

Legal name or entity, jurisdiction, contact, taxes, refunds, quote expiry, and who owns a licensee's modifications. Ask the lawyer also whether selling trading software this way raises adviser, commodity-trading-advisor or consumer-law questions.

## Dependencies

NumPy, SciPy, Polars, PyYAML, zstandard and Matplotlib keep their own licenses. None is bundled here.
