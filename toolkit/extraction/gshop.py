"""Selective, read-only extraction for the evidenced PW 1.2.6 premium catalog.

This is deliberately a structural extractor.  It preserves every source byte
privately, exposes only directly evidenced fields, and never resolves a product
reference from numeric equality alone.  It is not a store implementation.
"""
from __future__ import annotations

import hashlib
import os
import stat
import struct
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from toolkit.core.foundation import sha256
from toolkit.extraction.elements import PrivateRecordStore, _is_reparse

EXTRACTOR_ID = "tk03.premium-shop-selective"
EXTRACTOR_VERSION = "0.1.0"
GSHOP_RECORD_BYTES = 1288
GSHOP_RECORD_COUNT = 64
GSHOP_HEADER_BYTES = 8
GSHOP_CATEGORY_SLOTS = 8
GSHOP_CATEGORY_SLOT_BYTES = 564
GSHOP_SOURCE_BYTES = 86952
GSHOP_PRICE_DIVISOR = Decimal("100")
HISTORICAL_CATEGORY_COUNTS = (0, 6, 7, 3, 1, 4, 18, 25)


class GShopFormatError(RuntimeError):
    """The authorized source does not match the structurally evidenced variant."""


class GShopSafetyError(GShopFormatError):
    """A source or private-destination safety check failed."""


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_regular(path: Path) -> Path:
    candidate = path.absolute()
    for component in (candidate.parent, *candidate.parents):
        if _is_reparse(component):
            raise GShopSafetyError("source path contains a link or reparse point")
    if _is_reparse(candidate) or not candidate.is_file():
        raise GShopSafetyError("source must be a regular non-link file")
    return candidate


@dataclass(frozen=True)
class GShopSourceAuthorization:
    authorization_id: str
    path: str
    expected_sha256: str
    purpose: str = "TK-03-E05 structural premium-shop extraction and conversion"
    operations: tuple[str, ...] = ("read", "integrity-check", "structural-extract", "opaque-preservation", "convert")

    def validate(self) -> None:
        if not self.authorization_id or not Path(self.path).is_absolute():
            raise ValueError("authorization id and absolute source path are required")
        if len(self.expected_sha256) != 64 or any(char not in "0123456789abcdefABCDEF" for char in self.expected_sha256):
            raise ValueError("expected SHA-256 is required")
        required = {"read", "integrity-check", "structural-extract", "opaque-preservation", "convert"}
        if not required <= set(self.operations):
            raise ValueError("authorization must explicitly allow every E05 operation")

    def read_verified(self) -> bytes:
        self.validate()
        source = _safe_regular(Path(self.path))
        descriptor = os.open(source, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        try:
            before = os.fstat(descriptor)
            if not stat.S_ISREG(before.st_mode):
                raise GShopSafetyError("source is not a regular file")
            chunks: list[bytes] = []
            while True:
                chunk = os.read(descriptor, 1024 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            data = b"".join(chunks)
            after = os.fstat(descriptor)
            if (before.st_ino, before.st_size) != (after.st_ino, after.st_size):
                raise GShopSafetyError("source changed while being read")
        finally:
            os.close(descriptor)
        _safe_regular(source)
        if _digest(data).casefold() != self.expected_sha256.casefold():
            raise GShopSafetyError("source hash does not match authorization")
        return data


class GShopExtractor:
    """Evidence-bound parser for the 64-record historical premium catalog."""

    @staticmethod
    def _u32(data: bytes, offset: int) -> int:
        if offset < 0 or offset + 4 > len(data):
            raise GShopFormatError("truncated uint32")
        return struct.unpack_from("<I", data, offset)[0]

    @staticmethod
    def _i32(data: bytes, offset: int) -> int:
        if offset < 0 or offset + 4 > len(data):
            raise GShopFormatError("truncated int32")
        return struct.unpack_from("<i", data, offset)[0]

    @staticmethod
    def _price_decimal(raw: int) -> str:
        return format(Decimal(raw) / GSHOP_PRICE_DIVISOR, ".2f")

    @staticmethod
    def _decode_gbk_z(raw: bytes) -> str:
        payload = raw.split(b"\0", 1)[0]
        try:
            return payload.decode("gbk")
        except UnicodeDecodeError:
            return payload.decode("latin-1", errors="replace")

    @staticmethod
    def _ranges() -> list[dict[str, Any]]:
        records_start = GSHOP_HEADER_BYTES
        records_end = records_start + GSHOP_RECORD_COUNT * GSHOP_RECORD_BYTES
        ranges: list[dict[str, Any]] = [{"kind": "header", "offset": 0, "size": GSHOP_HEADER_BYTES}]
        ranges.extend({"kind": "record", "index": index, "offset": records_start + index * GSHOP_RECORD_BYTES, "size": GSHOP_RECORD_BYTES} for index in range(GSHOP_RECORD_COUNT))
        ranges.extend({"kind": "category_slot", "index": index, "offset": records_end + index * GSHOP_CATEGORY_SLOT_BYTES, "size": GSHOP_CATEGORY_SLOT_BYTES} for index in range(GSHOP_CATEGORY_SLOTS))
        return ranges

    def identify(self, data: bytes, authorization: GShopSourceAuthorization) -> dict[str, Any]:
        authorization.validate()
        if len(data) != GSHOP_SOURCE_BYTES:
            raise GShopFormatError("unexpected gshop.data byte length")
        timestamp, record_count = struct.unpack_from("<II", data, 0)
        if record_count != GSHOP_RECORD_COUNT:
            raise GShopFormatError("unexpected gshop record count")
        ranges = self._ranges()
        coverage = bytearray(len(data))
        for region in ranges:
            start, end = region["offset"], region["offset"] + region["size"]
            if end > len(data) or any(coverage[start:end]):
                raise GShopFormatError("source regions overlap or exceed source")
            coverage[start:end] = b"\x01" * (end - start)
        if any(value == 0 for value in coverage):
            raise GShopFormatError("source layout leaves uncovered bytes")
        category_counts = [0] * GSHOP_CATEGORY_SLOTS
        for index in range(GSHOP_RECORD_COUNT):
            offset = GSHOP_HEADER_BYTES + index * GSHOP_RECORD_BYTES
            category = self._i32(data, offset + 4)
            if category < 0 or category >= GSHOP_CATEGORY_SLOTS:
                raise GShopFormatError("record has an out-of-range category slot")
            category_counts[category] += 1
        if tuple(category_counts) != HISTORICAL_CATEGORY_COUNTS:
            raise GShopFormatError("record category distribution differs from the evidenced variant")
        return {
            "format": "gshop.data",
            "format_variant": "PW-1.2.6-historical-premium-catalog",
            "extractor_id": EXTRACTOR_ID,
            "extractor_version": EXTRACTOR_VERSION,
            "source_size": len(data),
            "source_sha256": _digest(data),
            "timestamp_raw": timestamp,
            "record_count": record_count,
            "record_bytes": GSHOP_RECORD_BYTES,
            "category_slot_count": GSHOP_CATEGORY_SLOTS,
            "category_slot_bytes": GSHOP_CATEGORY_SLOT_BYTES,
            "category_record_distribution": category_counts,
            "byte_coverage": {"covered": len(data), "uncovered": 0, "overlaps": 0, "regions": ranges},
            "limitations": [
                "category-slot internals are opaque unless independently evidenced",
                "product references remain NOT_DECODED without a proven representation and namespace",
                "sale option words 3..8 are preserved but not semantically named",
            ],
        }

    def _record(self, data: bytes, index: int, private_reference: dict[str, Any]) -> dict[str, Any]:
        offset = GSHOP_HEADER_BYTES + index * GSHOP_RECORD_BYTES
        raw = data[offset:offset + GSHOP_RECORD_BYTES]
        offers = []
        for slot in range(4):
            words = list(struct.unpack_from("<9I", raw, 148 + slot * 36))
            offers.append({
                "slot": slot,
                "price_raw_centigold": words[0],
                "price_gold_decimal": self._price_decimal(words[0]),
                "expire_time_raw": words[1],
                "duration_raw": words[2],
                "unknown_words": words[3:],
                "field_evidence": {"price_raw_centigold": "PROVEN", "price_gold_decimal": "EXACT_DECIMAL_DERIVATION", "expire_time_raw": "PROVEN", "duration_raw": "PROVEN", "unknown_words": "PRESERVED_NOT_DECODED"},
            })
        return {
            "original_id": f"gshop-record:{index:03d}",
            "index": index,
            "known": {
                "source_index": index,
                "activation_raw": self._i32(raw, 0),
                "category_slot": self._i32(raw, 4),
                "sub_category_raw": self._i32(raw, 8),
                "visual_reference": self._decode_gbk_z(raw[12:140]),
                "item_reference": {"raw_item_id": self._u32(raw, 140), "state": "NOT_DECODED", "reason": "numeric equality is not a proven product-reference relation"},
                "item_quantity_raw": self._u32(raw, 144),
                "offer_slots": offers,
            },
            "unknown": {"opaque_record": private_reference, "record_bytes_preserved": True},
        }

    def extract(self, authorization: GShopSourceAuthorization, store: PrivateRecordStore, *, record_indices: list[int] | None = None) -> dict[str, Any]:
        data = authorization.read_verified()
        identity = self.identify(data, authorization)
        selected = list(range(GSHOP_RECORD_COUNT)) if record_indices is None else sorted(set(record_indices))
        if not selected or any(not isinstance(index, int) or index < 0 or index >= GSHOP_RECORD_COUNT for index in selected):
            raise ValueError("selected record indices must be non-empty and in range")
        # Preserve every auxiliary byte in distinct evidence-bound pieces.  The
        # fixed 564-byte category slots are not claimed to be their semantic
        # internal layout.
        header = store.write_record("gshop_auxiliary", 0, data[:GSHOP_HEADER_BYTES])
        category_base = GSHOP_HEADER_BYTES + GSHOP_RECORD_COUNT * GSHOP_RECORD_BYTES
        category_slots = []
        for slot in range(GSHOP_CATEGORY_SLOTS):
            start = category_base + slot * GSHOP_CATEGORY_SLOT_BYTES
            category_slots.append({"slot": slot, **store.write_record("gshop_category_slot", slot, data[start:start + GSHOP_CATEGORY_SLOT_BYTES])})
        records = []
        for index in selected:
            start = GSHOP_HEADER_BYTES + index * GSHOP_RECORD_BYTES
            private = store.write_record("premium_shop_catalog", index, data[start:start + GSHOP_RECORD_BYTES])
            records.append(self._record(data, index, private))
        result = {
            "source_scope": "investigative_ir",
            "format": "json-ir",
            "category": "premium_shop_catalog",
            "classification": "PARTIAL",
            "limitations": identity["limitations"],
            "source_identity": identity,
            "auxiliary_regions": {"header": header, "category_slots": category_slots, "all_source_bytes_private": record_indices is None},
            "records": records,
        }
        result["result_hash"] = sha256(result)
        return result

    @staticmethod
    def conversion_source(extraction: dict[str, Any]) -> dict[str, Any]:
        return {key: extraction[key] for key in ("source_scope", "format", "category", "classification", "limitations", "records")}

    @staticmethod
    def reconstruct_private(store_root: Path) -> bytes:
        root = Path(store_root)
        pieces = [(root / "records/gshop_auxiliary/000000.bin").read_bytes()]
        pieces.extend((root / f"records/premium_shop_catalog/{index:06d}.bin").read_bytes() for index in range(GSHOP_RECORD_COUNT))
        pieces.extend((root / f"records/gshop_category_slot/{index:06d}.bin").read_bytes() for index in range(GSHOP_CATEGORY_SLOTS))
        return b"".join(pieces)
