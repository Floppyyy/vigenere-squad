# Signing and verification

`SHA256SUMS` lists the SHA-256 digest of every deposited artefact (results, data, report, documentation, traces). It is signed with [minisign](https://jedisct1.github.io/minisign/); the signature is `SHA256SUMS.minisig2`.

## Public key
- Key ID: `977E299BE200D526`
- The public key is the second line of `minisign.pub` (repository root).
- This key pair uses the minisign2 format: minisign 0.12 and earlier cannot verify it, use a current release.

## Verify
From the repository root (a clean checkout of the tag `v1.0.0` or the Zenodo archive):

```
minisign -Vm SHA256SUMS -p minisign.pub
python scripts/checksums.py --check
```

Expected: `Signature and comment signature verified`, then every file `OK` (on Linux or macOS, `sha256sum -c SHA256SUMS` is equivalent). Text files are stored with LF line endings (`.gitattributes`), so the digests match on every platform.

Do not run `make reproduce` or `python scripts/checksums.py` (without `--check`) in the checkout you are verifying: that regenerates `SHA256SUMS` and replaces the signed list. Verify first, or work in a copy.

## How the release was signed (author)
```
minisign -G -p minisign.pub -s <private key path outside the repository>
python scripts/checksums.py
minisign -Sm SHA256SUMS -s <private key path>
```
The last command writes `SHA256SUMS.minisig2`. The private key is never stored in the repository.