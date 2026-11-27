#!/usr/bin/env python3
"""Verify PulseShift OTA release artifacts in this public distribution repository.

Checks, for every release directory passed on the command line (or every
``releases/vX.Y.Z`` directory when given the repository root):

  * ``PulseShift-ota.json.sig`` is a valid P-256 ECDSA signature (DER) over
    ``b"PulseShift OTA manifest v1\\0" + manifest bytes`` made with the
    PulseShift OTA trust anchor (the same public key that is embedded in the
    PulseShift Android app and in the controller firmware).
  * The manifest carries the expected schema, version, asset name, hardware
    layout, chip, slot size, source commit, size, SHA-256 and notes bounds.
  * ``PulseShift.signed.bin`` matches the manifest byte count and SHA-256,
    starts with a valid ESP32 application image header, carries a valid 76-byte
    PSOT signature trailer (CRC-32 + ECDSA P-256 over the application image),
    and its embedded ESP32 application digest is consistent.
  * ``SHA256SUMS.txt``, when present, matches the actual file digests.

The trust anchor below is PUBLIC material (an uncompressed SEC1 P-256 point).
This tool never signs anything and requires no private key.

Requires: Python 3.9+ and the ``cryptography`` package.
"""

import hashlib
import json
import re
import sys
import zlib
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature, Prehashed
from cryptography.exceptions import InvalidSignature

# PulseShift OTA trust anchor: NIST P-256 public key, uncompressed SEC1 point
# (65 bytes). Public by design; embedded in the Android app and the firmware.
TRUST_ANCHOR = bytes.fromhex(
    "040072cffa71b451afe19b5472fe56220653ceb6ae1b534459f7be14ddc6939336cb"
    "0ea85068b48c51fda40f3af4725473085b51f1c4b1660e017fd1073ed1e13a"
)
MANIFEST_DOMAIN = b"PulseShift OTA manifest v1\x00"

ASSET = "PulseShift.signed.bin"
MANIFEST = "PulseShift-ota.json"
LAYOUT = "esp32-devkit-v1-4m-dual-1280k"
MAX_PACKAGE = 0x140000  # 1,280 KiB OTA slot
TRAILER_SIZE = 76
VERSION_RE = re.compile(r"(0|[1-9][0-9]{0,2})(\.(0|[1-9][0-9]{0,2})){2}")
SOURCE_RE = re.compile(r"[0-9a-f]{40}")


class VerificationError(Exception):
    pass


def _trailer_error(message):
    raise VerificationError(message)


def verify_trailer(package: bytes) -> None:
    """Verify the PSOT trailer of a signed firmware package."""
    if not 65536 + TRAILER_SIZE <= len(package) <= MAX_PACKAGE:
        _trailer_error(f"package size {len(package)} outside the OTA slot bounds")
    if package[0] != 0xE9:
        _trailer_error("missing ESP32 image header magic (0xE9)")
    if package[12:14] != b"\x00\x00":
        _trailer_error("unexpected ESP32 header extension fields")
    if package[32:36] != bytes.fromhex("3254cdab"):
        _trailer_error("unexpected ESP32 app descriptor magic")
    app = package[:-TRAILER_SIZE]
    trailer = package[-TRAILER_SIZE:]
    if trailer[0:4] != b"PSOT":
        _trailer_error("missing PSOT trailer magic")
    if trailer[4] != 1 or trailer[5] != 0:
        _trailer_error("unsupported PSOT trailer version/flags")
    crc32_expected = int.from_bytes(trailer[6:10], "little")
    if zlib.crc32(app) & 0xFFFFFFFF != crc32_expected:
        _trailer_error("PSOT CRC-32 mismatch")
    sig_len = int.from_bytes(trailer[10:12], "little")
    if sig_len != 64:
        _trailer_error("unexpected signature length")
    raw = trailer[12:76]
    digest = hashlib.sha256(app).digest()
    if app[23] == 1:
        # ESP32 hash-appended image: the final 32 bytes are the SHA-256 of the
        # image without those bytes (the ECDSA and CRC-32 cover the full image).
        if hashlib.sha256(app[:-32]).digest() != app[-32:]:
            _trailer_error("embedded ESP32 application digest mismatch")
    elif app[23] != 0:
        _trailer_error("invalid ESP32 application hash flag")
    signature = encode_dss_signature(
        int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")
    )
    try:
        public_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), TRUST_ANCHOR)
        public_key.verify(signature, digest, ec.ECDSA(Prehashed(hashes.SHA256())))
    except InvalidSignature as exc:
        _trailer_error(f"firmware signature does not match the trust anchor: {exc}")


def verify_release(directory: Path) -> dict:
    """Verify one release directory; returns summary info on success."""
    tag = directory.name
    if not re.fullmatch(r"v" + VERSION_RE.pattern, tag):
        raise VerificationError(f"{tag}: directory is not a v<semver> release folder")
    manifest_path = directory / MANIFEST
    signature_path = directory / (MANIFEST + ".sig")
    asset_path = directory / ASSET
    for path in (manifest_path, signature_path, asset_path):
        if not path.is_file():
            raise VerificationError(f"{tag}: missing required file {path.name}")

    document = manifest_path.read_bytes()
    signature = signature_path.read_bytes()
    if not 8 <= len(signature) <= 72:
        raise VerificationError(f"{tag}: manifest signature has an invalid length")
    public_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), TRUST_ANCHOR)
    try:
        public_key.verify(signature, MANIFEST_DOMAIN + document, ec.ECDSA(hashes.SHA256()))
    except InvalidSignature:
        raise VerificationError(f"{tag}: manifest signature does not match the trust anchor")

    try:
        meta = json.loads(document)
    except json.JSONDecodeError as exc:
        raise VerificationError(f"{tag}: manifest is not valid JSON: {exc}")
    if meta.get("schema") != 1:
        raise VerificationError(f"{tag}: unsupported manifest schema")
    version = meta.get("version")
    if not isinstance(version, str) or not VERSION_RE.fullmatch(version) or tag != f"v{version}":
        raise VerificationError(f"{tag}: manifest version does not match the release tag")
    if any(int(part) > 255 for part in version.split(".")) or version.startswith("0."):
        raise VerificationError(f"{tag}: invalid firmware version")
    if meta.get("asset") != ASSET or meta.get("layout") != LAYOUT or meta.get("chip") != "esp32":
        raise VerificationError(f"{tag}: unexpected asset, layout or chip")
    if meta.get("slotSize") != MAX_PACKAGE:
        raise VerificationError(f"{tag}: unexpected slot size")
    if not SOURCE_RE.fullmatch(str(meta.get("source", ""))):
        raise VerificationError(f"{tag}: invalid source commit")
    notes = meta.get("notes")
    if not isinstance(notes, str) or not notes.strip() or len(notes.encode()) > 16384:
        raise VerificationError(f"{tag}: release notes missing or out of bounds")

    package = asset_path.read_bytes()
    if len(package) != meta.get("size"):
        raise VerificationError(f"{tag}: package size does not match the manifest")
    if hashlib.sha256(package).hexdigest() != meta.get("sha256"):
        raise VerificationError(f"{tag}: package SHA-256 does not match the manifest")
    verify_trailer(package)

    sums = directory / "SHA256SUMS.txt"
    if sums.is_file():
        for line in sums.read_text().splitlines():
            if not line.strip():
                continue
            digest, _, name = line.strip().partition("  ")
            target = directory / name
            if not target.is_file():
                raise VerificationError(f"{tag}: SHA256SUMS references missing file {name}")
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise VerificationError(f"{tag}: SHA256SUMS mismatch for {name}")
    return {"version": version, "size": len(package), "sha256": meta["sha256"]}


def main(argv):
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path.cwd()
    directories = (
        [root]
        if (root / MANIFEST).is_file()
        else sorted(p for p in (root / "releases").glob("v*") if p.is_dir())
        if (root / "releases").is_dir()
        else []
    )
    if not directories:
        print("No release directories found.", file=sys.stderr)
        return 2
    failures = 0
    for directory in directories:
        try:
            info = verify_release(directory)
        except VerificationError as exc:
            failures += 1
            print(f"FAIL {directory.name}: {exc}", file=sys.stderr)
        else:
            print(f"OK   {directory.name}: firmware {info['size']} bytes, sha256 {info['sha256']}")
    if failures:
        print(f"{failures} release(s) failed verification.", file=sys.stderr)
        return 1
    print(f"All {len(directories)} release(s) verified against the PulseShift OTA trust anchor.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
