
import re
from collections import Counter
from pathlib import Path

from measurement import Measurement


# ============================================================
# A2L project configuration
# ============================================================

ASAP2_VERSION = "1 50"

PROJECT_NAME = "new_project"
PROJECT_DESCRIPTION = "Generated A2L project"

MODULE_NAME = "new_module"
MODULE_DESCRIPTION = ""

MEASUREMENT_DESCRIPTION = "measurement for symbol"


# ============================================================
# Data type configuration
#
# Format:
#     data_type: (compu_method, display_format, min_value, max_value)
# ============================================================

DATA_TYPE_CONFIG = {
    "UBYTE": (
        "CM_UBYTE",
        "%3.0",
        "0",
        "255",
    ),
    "SBYTE": (
        "CM_SBYTE",
        "%4.0",
        "-128",
        "127",
    ),
    "UWORD": (
        "CM_UWORD",
        "%5.0",
        "0",
        "65535",
    ),
    "SWORD": (
        "CM_SWORD",
        "%6.0",
        "-32768",
        "32767",
    ),
    "ULONG": (
        "CM_ULONG",
        "%10.0",
        "0",
        "4294967295",
    ),
    "SLONG": (
        "CM_SLONG",
        "%11.0",
        "-2147483648",
        "2147483647",
    ),
    "FLOAT32_IEEE": (
        "CM_FLOAT32",
        "%8.6",
        "-3.4028234663852886e38",
        "3.4028234663852886e38",
    ),
}


# ============================================================
# Variable filtering
# ============================================================

SKIP_VARIABLE_PATTERNS = [
    re.compile(r".*Table.*"),
    re.compile(r".*Coef.*"),
    re.compile(r".*husart0.*"),
    re.compile(r".*hcan0.*"),
    re.compile(r".*_lut.*"),
    re.compile(r".*ccp.*"),
    re.compile(r".*con.*"),
]


def should_skip_variable(name: str) -> bool:
    """
    Return True if the variable name matches an exclusion rule.
    """

    return any(
        pattern.match(name)
        for pattern in SKIP_VARIABLE_PATTERNS
    )


# ============================================================
# COMPU_METHOD generation
# ============================================================

def generate_compu_methods() -> list[str]:
    lines = []

    for data_type, config in DATA_TYPE_CONFIG.items():
        method_name, display_format, _, _ = config

        lines.extend([
            f'    /begin COMPU_METHOD {method_name} '
            f'"Identity conversion for {data_type}"',
            "      IDENTICAL",
            f'      "{display_format}"',
            '      ""',
            "    /end COMPU_METHOD",
            "",
        ])

    return lines


# ============================================================
# MEASUREMENT validation
# ============================================================

def validate_measurement(
    measurement: Measurement,
) -> tuple[bool, str]:
    """
    Check whether a Measurement can be written into A2L.

    Supported:
        - Scalar numeric variables
        - One-dimensional numeric arrays

    Not supported in this version:
        - Multidimensional arrays
        - Structures
        - Enumerations
        - Pointers
        - Unsupported data types
    """

    if measurement.data_type not in DATA_TYPE_CONFIG:
        return False, "unsupported_data_type"

    if not isinstance(measurement.address, int):
        return False, "invalid_address"

    if measurement.address < 0:
        return False, "invalid_address"

    dimensions = measurement.array_dimensions

    # Scalar variable.
    if not dimensions:
        return True, ""

    # Only one-dimensional arrays are supported.
    if len(dimensions) != 1:
        return False, "multidimensional_array"

    dimension = dimensions[0]

    if dimension is None or dimension <= 0:
        return False, "invalid_array_dimension"

    if measurement.array_size != dimension:
        return False, "array_size_mismatch"

    return True, ""


# ============================================================
# MEASUREMENT generation
# ============================================================

def generate_measurement(
    measurement: Measurement,
) -> list[str]:
    data_type = measurement.data_type

    if data_type is None:
        raise ValueError(
            f"Unsupported data type: {measurement.name}"
        )

    method_name, _, min_value, max_value = (
        DATA_TYPE_CONFIG[data_type]
    )

    lines = [
        f'    /begin MEASUREMENT {measurement.name} '
        f'"{MEASUREMENT_DESCRIPTION} {measurement.name}"',
        (
            f"      {data_type} {method_name} "
            f"0 0 {min_value} {max_value}"
        ),
        f"      ECU_ADDRESS 0x{measurement.address:X}",
    ]

    # One-dimensional array.
    if measurement.array_dimensions:
        array_size = measurement.array_dimensions[0]

        lines.append(
            f"      MATRIX_DIM {array_size} 1 1"
        )

    lines.extend([
        "    /end MEASUREMENT",
        "",
    ])

    return lines


# ============================================================
# A2L text generation
# ============================================================

def generate_a2l(
    measurements: list[Measurement],
) -> tuple[str, dict[str, int]]:
    """
    Generate a complete A2L file.

    Returns:
        A2L text and generation statistics.
    """

    output_lines = [
        f"ASAP2_VERSION {ASAP2_VERSION}",
        "",
        (
            f'/begin PROJECT {PROJECT_NAME} '
            f'"{PROJECT_DESCRIPTION}"'
        ),
        f'  /begin MODULE {MODULE_NAME} "{MODULE_DESCRIPTION}"',
        "",
    ]

    # COMPU_METHOD definitions.
    output_lines.extend(
        generate_compu_methods()
    )

    # Measurement generation.
    statistics = Counter()

    # Avoid duplicate measurement names.
    generated_names = set()

    for measurement in measurements:

        if should_skip_variable(measurement.name):
            statistics["excluded_by_name"] += 1
            continue

        valid, reason = validate_measurement(measurement)

        if not valid:
            statistics[reason] += 1
            continue

        if measurement.name in generated_names:
            statistics["duplicate_name"] += 1
            continue

        output_lines.extend(
            generate_measurement(measurement)
        )

        generated_names.add(measurement.name)
        statistics["generated"] += 1

    # Close MODULE and PROJECT.
    output_lines.extend([
        "  /end MODULE",
        "/end PROJECT",
        "",
    ])

    return "\n".join(output_lines), dict(statistics)


# ============================================================
# File output
# ============================================================

def write_a2l(
    measurements: list[Measurement],
    output_path: Path,
) -> dict[str, int]:
    """
    Generate and write the final A2L file.
    """

    a2l_text, statistics = generate_a2l(
        measurements
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        a2l_text,
        encoding="utf-8",
        newline="\n",
    )

    print()
    print("========== A2L Generation Summary ==========")
    print(f"Output file          : {output_path}")
    print(f"Generated MEASUREMENT: {statistics.get('generated', 0)}")

    for reason, count in sorted(statistics.items()):
        if reason == "generated":
            continue

        print(f"{reason:<22}: {count}")

    print("============================================")

    return statistics
