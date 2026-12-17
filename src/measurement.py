
from dataclasses import dataclass
from typing import Optional

from dwarf_parser import Variable
from type_mapper import map_a2l_data_type


# ============================================================
# Configuration
# ============================================================

DEFAULT_COMPU_METHOD = "NO_COMPU_METHOD"


# ============================================================
# Data structures
# ============================================================

@dataclass
class Measurement:
    """
    Unified measurement data model.

    This class stores information extracted from DWARF
    and the corresponding A2L data type mapping.

    It does not decide whether the variable should be
    generated into the final A2L file.
    """

    # --------------------------------------------------------
    # Basic information
    # --------------------------------------------------------

    name: str
    address: int

    # --------------------------------------------------------
    # A2L data type
    # --------------------------------------------------------

    data_type: Optional[str]

    # --------------------------------------------------------
    # DWARF type information
    # --------------------------------------------------------

    type_name: Optional[str]
    base_type: Optional[str]
    bit_width: Optional[int]
    encoding: Optional[int]

    # --------------------------------------------------------
    # Array information
    # --------------------------------------------------------

    array_dimensions: tuple[Optional[int], ...]
    array_size: Optional[int]

    # --------------------------------------------------------
    # A2L conversion
    # --------------------------------------------------------

    conversion_method: str = DEFAULT_COMPU_METHOD


# ============================================================
# Single variable conversion
# ============================================================

def create_measurement(
    variable: Variable,
) -> Measurement:
    """
    Convert one DWARF variable into a Measurement object.

    Unsupported A2L data types are preserved as None.
    No variable filtering is performed here.
    """

    data_type = map_a2l_data_type(variable)

    return Measurement(
        name=variable.name,
        address=variable.address,

        data_type=data_type,

        type_name=variable.type_name,
        base_type=variable.base_type,
        bit_width=variable.bit_width,
        encoding=variable.encoding,

        array_dimensions=variable.array_dimensions,
        array_size=variable.array_size,

        conversion_method=DEFAULT_COMPU_METHOD,
    )


# ============================================================
# Batch conversion
# ============================================================

def build_measurements(
    variables: list[Variable],
) -> list[Measurement]:
    """
    Convert all DWARF variables into Measurement objects.

    This function does not filter variables by name,
    address, scope, or A2L generation rules.
    """

    return [
        create_measurement(variable)
        for variable in variables
    ]
