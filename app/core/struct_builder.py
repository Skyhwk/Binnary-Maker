from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import struct
from typing import Any


SUPPORTED_ENDIANNESS = {"little": "<", "big": ">"}
SUPPORTED_TYPES = {"char", "bool", "int32", "uint8"}


@dataclass(slots=True)
class FieldDef:
    name: str
    type: str
    length: int | None = None


class ProfileError(ValueError):
    """Raised when profile content is invalid."""


def _normalize_field(field: dict[str, Any]) -> FieldDef:
    if "name" not in field or "type" not in field:
        raise ProfileError("Setiap field wajib memiliki 'name' dan 'type'.")

    field_name = str(field["name"]).strip()
    field_type = str(field["type"]).strip().lower()

    if not field_name:
        raise ProfileError("Nama field tidak boleh kosong.")
    if field_type not in SUPPORTED_TYPES:
        raise ProfileError(f"Tipe field tidak didukung: {field_type}")

    length = field.get("length")
    if field_type == "char":
        if length is None:
            raise ProfileError(f"Field '{field_name}' tipe char wajib memiliki 'length'.")
        try:
            length = int(length)
        except (TypeError, ValueError) as exc:
            raise ProfileError(f"Length field '{field_name}' harus angka.") from exc
        if length <= 0:
            raise ProfileError(f"Length field '{field_name}' harus > 0.")
    else:
        length = None

    return FieldDef(name=field_name, type=field_type, length=length)


def load_profile(profile_path: str | Path) -> dict[str, Any]:
    path = Path(profile_path)
    if not path.exists():
        raise ProfileError(f"Profile tidak ditemukan: {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProfileError(f"JSON profile tidak valid: {exc}") from exc

    return validate_profile_data(data)


def validate_profile_data(data: dict[str, Any]) -> dict[str, Any]:
    if "name" not in data or "fields" not in data:
        raise ProfileError("Profile wajib memiliki 'name' dan 'fields'.")

    endianness = str(data.get("endianness", "little")).lower()
    if endianness not in SUPPORTED_ENDIANNESS:
        raise ProfileError("Endianness harus 'little' atau 'big'.")

    raw_fields = data.get("fields")
    if not isinstance(raw_fields, list) or not raw_fields:
        raise ProfileError("'fields' harus list dan tidak boleh kosong.")

    fields = [_normalize_field(field) for field in raw_fields]
    validated = {
        "name": str(data["name"]),
        "endianness": endianness,
        "fields": fields,
    }
    if not validated["name"].strip():
        raise ProfileError("Nama profile tidak boleh kosong.")
    return validated


def build_struct_format(profile: dict[str, Any]) -> str:
    """Generate Python struct format string from profile."""
    endianness = profile["endianness"]
    prefix = SUPPORTED_ENDIANNESS[endianness]

    parts: list[str] = [prefix]
    for field in profile["fields"]:
        if field.type == "char":
            parts.append(f"{field.length}s")
        elif field.type in {"bool", "uint8"}:
            parts.append("B")
        elif field.type == "int32":
            parts.append("i")
        else:
            raise ProfileError(f"Tipe tidak didukung: {field.type}")

    return "".join(parts)


def expected_size(profile: dict[str, Any]) -> int:
    fmt = build_struct_format(profile)
    return struct.calcsize(fmt)


def generate_c_struct(profile: dict[str, Any], struct_name: str = "DeviceConfig") -> str:
    lines = ["#pragma pack(push, 1)", f"struct {struct_name}", "{"]  # packed without padding
    for field in profile["fields"]:
        if field.type == "char":
            lines.append(f"    char {field.name}[{field.length}];")
        elif field.type in {"bool", "uint8"}:
            lines.append(f"    uint8_t {field.name};")
        elif field.type == "int32":
            lines.append(f"    int32_t {field.name};")
    lines.extend(["};", "#pragma pack(pop)"])
    return "\n".join(lines)
