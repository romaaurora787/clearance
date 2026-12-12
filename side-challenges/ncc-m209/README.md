# NCC Group: M-209 cipher machine (Mechanical Encryption)

`m209.py` simulates the Hagelin M-209. To reproduce the decryption:

```sh
python m209.py "FGIKOPRSUVWYZ,DFGKLMOTUY,ADEFGIORTUVX,ACFGHILMRSU,BCDEFJKLPS,EFGHIJLMNP" "1-0 2-0*2 0-3 0-5*3 0-6 2-4 3-6" LONDON "$(cat ciphertext_fixed.txt)" --decrypt
```

The supplied material has two faults, which we found because the output was nearly English:

1. **A missing pin.** With wheel 1 as printed (`fgikoprsuwyz`), a letter is wrong every few words. Adding **V** fixes all of them.
2. **Two extra letters.** The text breaks after "AGENTS COMMUNICAT" and again after "WHISPER THE UN". Deleting the `u` at position 415 and the `l` at position 527 of the ciphertext (counting from 0) restores it.

The recovered message is in [`plaintext.txt`](plaintext.txt). Its repeated passage is **WHISPER THE UNSEEN NETWORK CONTINUES TO OPERATE**.
