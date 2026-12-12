# NCC Group challenges: all three solved

**Reviewed and accepted by NCC Group at SpyHack 2026.** Full write-up, with method, plaintexts and checks: **[NCC_Group_Solutions.pdf](NCC_Group_Solutions.pdf)**.

| Challenge | Method | Key passage |
|---|---|---|
| **Manual Cryptography**: M-138-A strip cipher | Found the shift of all 25 strips at once by scoring which arrangement makes neighbouring strips form English letter pairs | WHERE SECRETS LIE, THE PAST IS NEVER TRULY SILENT |
| **Mechanical Encryption**: M-209 cipher machine | Built a simulator, then found and fixed three faults in the supplied material | WHISPER THE UNSEEN NETWORK CONTINUES TO OPERATE |
| **Morse Transmission Interception** | Decoded 840 tones into 84 two-digit groups, reversed the digits and looked each group up in the code book | EMPIRES FALL, BORDERS CHANGE AND SECRETS FADE, BUT THE TRUTH SURVIVES |

The three messages tell one story: the strip report points to the M-209 message, which points to the Morse, which closes **Operation SILENT SIGNAL**.

## Reproduce the M-209 decryption

```sh
python m209.py "FGIKOPRSUVWYZ,DFGKLMOTUY,ADEFGIORTUVX,ACFGHILMRSU,BCDEFJKLPS,EFGHIJLMNP" "1-0 2-0*2 0-3 0-5*3 0-6 2-4 3-6" LONDON "$(cat ciphertext_fixed.txt)" --decrypt
```

The three faults: wheel 1 was missing a **V**, and the ciphertext had an extra `u` at position 415 and an extra `l` at position 527 (counting from 0). `ciphertext.txt` is the original and `plaintext.txt` is the recovered message.
