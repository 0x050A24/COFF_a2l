
from collections import Counter

from config import INPUT_OUT, OUTPUT_A2L
from measurement import build_measurements
from ofd import start_ofd
from dwarf_parser import (
    build_die_index,
    parse_variables,
)
from a2l_writer import write_a2l


# ============================================================
# Diagnostic configuration
# ============================================================

WIDTH_CHECK_NAMES = {
    "MW_adcInitFlag",
    "OverrunFlag",
    "rtInfF",
    "rtMinusInfF",
    "rtNaNF",
    "runModel",
    "stopRequested",
    "H2MOTOR_CANB_DW",
    "mySpi",
}


# ============================================================
# Diagnostic functions
# ============================================================

def print_width_check(variables):
    print()
    print("========== Base Type Width Check ==========")

    for variable in variables:
        if variable.name not in WIDTH_CHECK_NAMES:
            continue

        print(
            f"{variable.name:<28}"
            f"TYPE={str(variable.type_name):<18}"
            f"BASE={str(variable.base_type):<16}"
            f"WIDTH={str(variable.bit_width):<6}"
            f"ENCODING={variable.encoding}"
        )

        if variable.array_dimensions:
            print(
                f"    DIMENSIONS={variable.array_dimensions}"
                f"  ARRAY_SIZE={variable.array_size}"
            )

    print("===========================================")


def print_measurement_summary(measurements):
    supported = [
        item for item in measurements
        if item.data_type is not None
    ]

    unsupported = [
        item for item in measurements
        if item.data_type is None
    ]

    print()
    print("========== Measurement Summary ==========")
    print(f"Total candidates     : {len(measurements)}")
    print(f"Supported data types : {len(supported)}")
    print(f"Unsupported types    : {len(unsupported)}")
    print("------------------------------------------")

    type_counter = Counter(
        (item.type_name, item.data_type)
        for item in supported
    )

    print("Supported type mapping:")

    for (type_name, data_type), count in sorted(
        type_counter.items(),
        key=lambda item: str(item[0]),
    ):
        print(
            f"{str(type_name):<20}"
            f"{str(data_type):<18}"
            f"Count={count}"
        )

    if unsupported:
        print()
        print("Unsupported variables:")

        for item in unsupported:
            print(
                f"{item.name:<28}"
                f"TYPE={item.type_name}"
            )

    print("==========================================")


def print_array_summary(variables):
    arrays = [
        variable for variable in variables
        if variable.array_dimensions
    ]

    print()
    print("========== DWARF Array Summary ==========")

    for variable in sorted(
        arrays,
        key=lambda item: item.name,
    ):
        print(
            f"{variable.name:<28}"
            f"DIMENSIONS={str(variable.array_dimensions):<18}"
            f"SIZE={variable.array_size}"
        )

    print("-----------------------------------------")
    print(f"Array variables : {len(arrays)}")
    print("=========================================")


# ============================================================
# Main
# ============================================================

def main():

    # --------------------------------------------------------
    # Parse DWARF
    # --------------------------------------------------------

    process = start_ofd(INPUT_OUT)

    if process.stdout is None:
        process.kill()
        raise RuntimeError(
            "Failed to capture OFD2000 stdout"
        )

    try:
        die_index = build_die_index(
            process.stdout
        )
    finally:
        process.stdout.close()

    return_code = process.wait()

    if return_code != 0:
        raise RuntimeError(
            f"OFD2000 failed with code {return_code}"
        )

    dwarf_variables = parse_variables(die_index)

    print()
    print("========== DWARF Summary ==========")
    print(f"DWARF variables : {len(dwarf_variables)}")
    print("===================================")

    # --------------------------------------------------------
    # DWARF diagnostics
    # --------------------------------------------------------

    print_width_check(dwarf_variables)
    print_array_summary(dwarf_variables)

    # --------------------------------------------------------
    # Build measurements
    # --------------------------------------------------------

    measurements = build_measurements(
        dwarf_variables
    )

    print_measurement_summary(measurements)

    # --------------------------------------------------------
    # Generate A2L
    # --------------------------------------------------------

    write_a2l(
        measurements,
        OUTPUT_A2L,
    )


if __name__ == "__main__":
    main()
