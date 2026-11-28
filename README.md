# melody-in-frame

[![make.fun bounty](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![make.fun rank](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/a5044673838-gif/melody-in-frame/rank.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![make.fun reward](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/a5044673838-gif/melody-in-frame/reward.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)

Entry for make.fun's **"Melody in Frame: Show Your SYMPHONY Prelude Notes"** bounty ($10 in USDC).

The program renders a 1024x1024 "Your Melody" card (`entry.png`) showing the entrant's eight-note SYMPHONY melody, derived publicly from their BNB Chain wallet address with the sponsor's published recipe — no sign-up, no payment, no registration involved.

Honest note: the wallet has **not** registered for Prelude, so no Melody No. has been assigned. The card shows the site's own wording for that state instead of inventing a number:

> Your Melody number is assigned when you register for Prelude.

## Run it

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or pass an output path
ENTRY_OUTPUT=out.png python3 main.py
```

Requires only Python 3.13 (standard library only, no network). The program is deterministic: repeated runs produce byte-identical PNGs.

## Derivation recipe

From the sponsor's published recipe (`melody.js`):

1. `keccak-256` of the 20 raw wallet address bytes.
2. Note `i` = `SCALE[hash_byte[i] mod 10]` for `i` in 0..7, where `SCALE = [C4, D4, E4, G4, A4, C5, D5, E5, G5, A5]`.
3. Note `i` lasts 0.5 beat if `hash_byte[8+i]` is even, else 1 beat.

Wallet: `0x306420fE5ef115C751F25E8A7CC2d02E8120e682`

Verified hash: `0xf66f832a494afa56a05386508fa2a0e0c7d35358879fb85e0ae8e276864fd480` (the program self-checks this and fails loudly on mismatch).

Verified melody: **D5 (0.5), D4 (1), D4 (0.5), E4 (0.5), G4 (1), A4 (0.5), C4 (0.5), D5 (0.5)**.

Note: `hashlib.sha3_256` is not keccak-256 (different padding), so the program implements keccak-256 in pure Python.
