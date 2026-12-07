# Signing and verification

`SHA256SUMS` lists the SHA-256 of every deposited file (`python scripts/checksums.py`). It is signed with [minisign](https://jedisct1.github.io/minisign/).

## Public key
Key ID: `977E299BE200D526`  
The public key itself is the second line of `minisign.pub` (repository root).  
Note: this key pair uses the minisign2 format; minisign 0.12 and earlier cannot verify it (use a current minisign release).
The same public key is in `minisign.pub` at the repository root.

## Verify
```
minisign -Vm SHA256SUMS -p minisign.pub
python scripts/checksums.py --check     # or: sha256sum -c SHA256SUMS

Text files are stored with LF line endings (.gitattributes), so digests match on every platform.
```
Expected: `Signature and comment signature verified`, then every file `OK`.

## How the release was signed (author)
```
minisign -G -p minisign.pub -s <private key path outside the repository>
python scripts/checksums.py
minisign -Sm SHA256SUMS -s <private key path>      # writes SHA256SUMS.minisig2 (minisign2 format)
```
The private key is never stored in the repository.