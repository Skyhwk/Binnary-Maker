from __future__ import annotations

import struct
from typing import Any

from .struct_builder import ProfileError, build_struct_format, expected_size


def _decode_char(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("utf-8", errors="ignore")


def deserialize_data(profile: dict[str, Any], binary_data: bytes) -> dict[str, Any]:
    fmt = build_struct_format(profile)
    expected = expected_size(profile)
    if len(binary_data) != expected:
        raise ProfileError(
            f"Ukuran file tidak sesuai profile. Ditemukan={len(binary_data)} Expected={expected}"
        )

    unpacked = struct.unpack(fmt, binary_data)
    result: dict[str, Any] = {}

    for field, raw_value in zip(profile["fields"], unpacked):
        if field.type == "char":
            result[field.name] = _decode_char(raw_value)
        elif field.type == "bool":
            result[field.name] = bool(raw_value)
        elif field.type in {"uint8", "int32"}:
            result[field.name] = int(raw_value)
        else:
            raise ProfileError(f"Tipe field tidak didukung: {field.type}")

    return result
