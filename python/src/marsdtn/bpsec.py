"""BPSec-style protection of a bundle and its size overhead (Section 3.4 and 4.3).

The bundle encoding is simplified: fields are fixed-width instead of CBOR, so
this is not an interoperable BPv7 implementation. The cryptography is real
(HMAC-SHA-256 and AES-GCM from the `cryptography` package), and the block sizes
match the 52 and 48 bytes used in the paper:

    BIB = 20-byte block header + 32-byte HMAC-SHA-256 tag
    BCB = 20-byte block header + 12-byte IV + 16-byte GCM tag
"""

import hmac
import os
import struct
from hashlib import sha256

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HEADER_BYTES = 20
BIB_BYTES = HEADER_BYTES + 32
BCB_BYTES = HEADER_BYTES + 12 + 16
PRIMARY = struct.Struct(">IIQ")  # source node, sol, sequence number


class SecurityError(ValueError):
    """The bundle failed an integrity, decryption or freshness check."""


def derive_key(master: bytes, node_id: int, sol: int, purpose: bytes) -> bytes:
    """Key = f(node ID, sol), computable before the mission without a handshake."""
    return hmac.new(master, purpose + struct.pack(">II", node_id, sol), sha256).digest()


def _block_header(block_type: int, length: int) -> bytes:
    return struct.pack(">BBHI", block_type, 1, 0, length).ljust(HEADER_BYTES, b"\0")


def protect(master: bytes, node_id: int, sol: int, sequence: int, payload: bytes) -> bytes:
    """Encrypt the payload (BCB), then authenticate the whole bundle (BIB)."""
    primary = PRIMARY.pack(node_id, sol, sequence)
    iv = os.urandom(12)
    sealed = AESGCM(derive_key(master, node_id, sol, b"bcb")).encrypt(iv, payload, primary)
    ciphertext, tag = sealed[:-16], sealed[-16:]
    bcb = _block_header(12, len(ciphertext)) + iv + tag
    body = primary + bcb + ciphertext
    bib_header = _block_header(11, len(body))
    key = derive_key(master, node_id, sol, b"bib")
    return body + bib_header + hmac.new(key, body + bib_header, sha256).digest()


def unprotect(master: bytes, bundle: bytes, last_sequence: int = -1) -> tuple[int, int, bytes]:
    """Verify and decrypt. Returns (node ID, sequence, payload)."""
    if len(bundle) < PRIMARY.size + BCB_BYTES + BIB_BYTES:
        raise SecurityError("bundle is too short")
    signed, mac = bundle[:-32], bundle[-32:]
    node_id, sol, sequence = PRIMARY.unpack_from(bundle)
    key = derive_key(master, node_id, sol, b"bib")
    if not hmac.compare_digest(hmac.new(key, signed, sha256).digest(), mac):
        raise SecurityError("integrity check failed")
    if sequence <= last_sequence:
        raise SecurityError("stale sequence number")
    primary = signed[: PRIMARY.size]
    bcb = signed[PRIMARY.size : PRIMARY.size + BCB_BYTES]
    ciphertext = signed[PRIMARY.size + BCB_BYTES : -HEADER_BYTES]
    iv, tag = bcb[HEADER_BYTES : HEADER_BYTES + 12], bcb[-16:]
    try:
        cipher = AESGCM(derive_key(master, node_id, sol, b"bcb"))
        return node_id, sequence, cipher.decrypt(iv, ciphertext + tag, primary)
    except InvalidTag as error:
        raise SecurityError("decryption failed") from error


def overhead_percent(payload_bytes, overhead_bytes: int = BIB_BYTES + BCB_BYTES):
    """Security bytes as a share of all transmitted bytes."""
    return 100 * overhead_bytes / (payload_bytes + overhead_bytes)
