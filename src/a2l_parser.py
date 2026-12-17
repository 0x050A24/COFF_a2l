
import re

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class A2LObject:
    name: str
    object_type: str
    data_type: Optional[str]
    address: Optional[int]
    conversion_method: Optional[str]
    array_size: Optional[int]


def parse_measurement_block(
    block: str,
) -> Optional[A2LObject]:
    """
    Parse one A2L MEASUREMENT block.
    """

    def get_commented_field(
        field_name: str,
    ) -> Optional[str]:

        pattern = (
            rf"/\*\s*{re.escape(field_name)}\s*\*/"
            rf"\s*(\S+)"
        )

        match = re.search(pattern, block)

        if match is None:
            return None

        return match.group(1)

    name = get_commented_field("Name")

    if not name:
        return None

    data_type = get_commented_field("Data type")

    conversion_method = get_commented_field(
        "Conversion method"
    )

    address_match = re.search(
        r"\bECU_ADDRESS\s+(0x[0-9a-fA-F]+|\d+)",
        block,
    )

    address = None

    if address_match is not None:
        address = int(address_match.group(1), 0)

    array_match = re.search(
        r"\bARRAY_SIZE\s+(\d+)",
        block,
    )

    array_size = None

    if array_match is not None:
        array_size = int(array_match.group(1))

    return A2LObject(
        name=name,
        object_type="MEASUREMENT",
        data_type=data_type,
        address=address,
        conversion_method=conversion_method,
        array_size=array_size,
    )


def parse_a2l(
    a2l_file: Path,
) -> list[A2LObject]:
    """
    Parse all MEASUREMENT objects in an A2L file.
    """

    if not a2l_file.is_file():
        raise FileNotFoundError(
            f"A2L file not found: {a2l_file}"
        )

    content = a2l_file.read_text(
        encoding="utf-8",
        errors="replace",
    )

    pattern = re.compile(
        r"/begin\s+MEASUREMENT\b"
        r"(.*?)"
        r"/end\s+MEASUREMENT\b",
        re.DOTALL,
    )

    objects = []

    for match in pattern.finditer(content):
        block = match.group(1)

        obj = parse_measurement_block(block)

        if obj is not None:
            objects.append(obj)

    return objects
