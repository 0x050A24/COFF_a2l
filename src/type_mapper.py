
from typing import Optional

from dwarf_parser import Variable


# ============================================================
# Variable-specific overrides
# ============================================================

VARIABLE_TYPE_OVERRIDES: dict[str, str] = {
    "CANB_Error": "UBYTE",
    "CheckSum_RX_Cal": "UBYTE",
    "CheckSum_TX": "UBYTE",
    "Enable_State_TX": "UBYTE",
    "Fault": "UBYTE",
    "PosRefMode": "UBYTE",
}


# ============================================================
# Typedef mapping
# ============================================================

TYPEDEF_MAP: dict[str, str] = {
    "real32_T": "FLOAT32_IEEE",
    "uint32_T": "ULONG",
    "boolean_T": "UBYTE",
    "uint16_T": "UWORD",
}


# ============================================================
# Primitive type mapping
#
# Key:
#     (bit_width, encoding)
#
# DWARF encoding:
#     4 = floating point
#     5 = signed integer
#     7 = unsigned integer
# ============================================================

BASE_TYPE_MAP: dict[tuple[int, int], str] = {
    (8, 7): "UBYTE",
    (16, 7): "UWORD",
    (32, 7): "ULONG",

    (8, 5): "SBYTE",
    (16, 5): "SWORD",
    (32, 5): "SLONG",

    (32, 4): "FLOAT32_IEEE",
}


# ============================================================
# Type mapping
# ============================================================

def map_a2l_data_type(
    variable: Variable,
) -> Optional[str]:

    # 1. Variable-specific override.
    override = VARIABLE_TYPE_OVERRIDES.get(
        variable.name
    )

    if override is not None:
        return override

    # 2. Typedef mapping.
    if variable.type_name is not None:
        data_type = TYPEDEF_MAP.get(
            variable.type_name
        )

        if data_type is not None:
            return data_type

    # 3. Reject unsupported widths.
    if variable.bit_width not in (8, 16, 32):
        return None

    if variable.encoding is None:
        return None

    # 4. Primitive type fallback.
    return BASE_TYPE_MAP.get(
        (
            variable.bit_width,
            variable.encoding,
        )
    )
