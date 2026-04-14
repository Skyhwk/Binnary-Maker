from __future__ import annotations

import struct
from typing import Any

from .struct_builder import ProfileError, build_struct_format, expected_size


def _encode_char(value: Any, length: int, field_name: str) -> bytes:
    text = "" if value is None else str(value)
    raw = text.encode("utf-8")
    if len(raw) > length:
        raise ProfileError(
            f"Field '{field_name}' melebihi panjang maksimum {length} byte."
        )
    return raw.ljust(length, b"\x00")


def _encode_int(value: Any, field_name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ProfileError(f"Field '{field_name}' harus berupa angka integer.") from exc


def serialize_data(profile: dict[str, Any], values: dict[str, Any]) -> bytes:
    fmt = build_struct_format(profile)
    packed_values: list[Any] = []

    for field in profile["fields"]:
        field_name = field.name
        value = values.get(field_name)

        if field.type == "char":
            packed_values.append(_encode_char(value, field.length, field_name))
        elif field.type == "bool":
            packed_values.append(1 if bool(value) else 0)
        elif field.type == "uint8":
            num = _encode_int(value, field_name)
            if not 0 <= num <= 255:
                raise ProfileError(f"Field '{field_name}' untuk uint8 harus 0..255.")
            packed_values.append(num)
        elif field.type == "int32":
            num = _encode_int(value, field_name)
            if not -(2**31) <= num <= (2**31 - 1):
                raise ProfileError(
                    f"Field '{field_name}' untuk int32 harus dalam rentang 32-bit."
                )
            packed_values.append(num)
        else:
            raise ProfileError(f"Tipe field tidak didukung: {field.type}")

    binary = struct.pack(fmt, *packed_values)
    expected = expected_size(profile)
    if len(binary) != expected:
        raise ProfileError(
            f"Ukuran binary tidak sesuai. Dihasilkan={len(binary)} Expected={expected}"
        )
    return binary
