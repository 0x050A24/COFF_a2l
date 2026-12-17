
import re
import xml.etree.ElementTree as ET

from dataclasses import dataclass
from math import prod
from typing import Optional, IO, TypedDict


# ============================================================
# Data structures
# ============================================================

class TypeInfo(TypedDict):
    type_name: Optional[str]
    base_type: Optional[str]
    bit_width: Optional[int]
    encoding: Optional[int]
    array_dimensions: list[Optional[int]]


@dataclass
class Variable:
    name: str
    address: int
    type_ref: str

    type_name: Optional[str] = None
    base_type: Optional[str] = None
    bit_width: Optional[int] = None
    encoding: Optional[int] = None

    array_dimensions: tuple[Optional[int], ...] = ()
    array_size: Optional[int] = None

    external: bool = False


# ============================================================
# XML helpers
# ============================================================

def get_tag(element: ET.Element) -> str:
    return element.tag.split("}")[-1]


def get_child_dies(
    die: ET.Element,
) -> list[ET.Element]:

    return [
        child
        for child in die
        if get_tag(child) == "die"
    ]


def parse_integer(
    value: Optional[str],
) -> Optional[int]:

    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    try:
        return int(value, 0)
    except ValueError:
        try:
            return int(value, 10)
        except ValueError:
            return None


def get_attribute_value(
    die: ET.Element,
    attribute_name: str,
) -> Optional[str]:

    for attribute in die:
        if get_tag(attribute) != "attribute":
            continue

        attr_name = None
        attr_value = None

        for item in attribute:
            item_name = get_tag(item)

            if item_name == "type":
                attr_name = item.text

            elif item_name == "value":
                for value_item in item:
                    value_name = get_tag(value_item)

                    if value_name == "ref":
                        attr_value = value_item.get("idref")
                    else:
                        attr_value = value_item.text

        if attr_name == attribute_name:
            return attr_value

    return None


def get_die_tag(
    die: ET.Element,
) -> Optional[str]:

    for child in die:
        if get_tag(child) == "tag":
            return child.text

    return None


# ============================================================
# Array parsing
# ============================================================

def parse_array_dimensions(
    array_die: ET.Element,
) -> list[Optional[int]]:
    """
    Parse dimensions from DW_TAG_array_type.

    Supports:
        DW_AT_count
        DW_AT_lower_bound + DW_AT_upper_bound

    Unknown or invalid dimensions are represented by None.
    """

    dimensions = []

    for subrange_die in get_child_dies(array_die):

        if get_die_tag(subrange_die) != "DW_TAG_subrange_type":
            continue

        # ----------------------------------------------------
        # Method 1: DW_AT_count
        # ----------------------------------------------------

        count = parse_integer(
            get_attribute_value(
                subrange_die,
                "DW_AT_count",
            )
        )

        if count is not None:
            dimensions.append(
                count if count > 0 else None
            )
            continue

        # ----------------------------------------------------
        # Method 2: lower bound + upper bound
        # ----------------------------------------------------

        lower_bound = parse_integer(
            get_attribute_value(
                subrange_die,
                "DW_AT_lower_bound",
            )
        )

        upper_bound = parse_integer(
            get_attribute_value(
                subrange_die,
                "DW_AT_upper_bound",
            )
        )

        # C array default lower bound is 0.
        if lower_bound is None:
            lower_bound = 0

        if upper_bound is None:
            dimensions.append(None)
            continue

        dimension = upper_bound - lower_bound + 1

        if dimension <= 0:
            dimensions.append(None)
        else:
            dimensions.append(dimension)

    return dimensions


# ============================================================
# DIE index
# ============================================================

def build_die_index(
    xml_stream: IO[bytes],
) -> dict[str, ET.Element]:

    die_index = {}

    for event, elem in ET.iterparse(
        xml_stream,
        events=("end",),
    ):

        if get_tag(elem) != "die":
            continue

        die_id = elem.get("id")

        if die_id is not None:
            die_index[die_id] = elem

    return die_index


# ============================================================
# Type resolution
# ============================================================

def resolve_type(
    type_ref: str,
    die_index: dict[str, ET.Element],
) -> TypeInfo:

    visited = set()
    current_ref = type_ref

    result: TypeInfo = {
        "type_name": None,
        "base_type": None,
        "bit_width": None,
        "encoding": None,
        "array_dimensions": [],
    }

    while current_ref is not None:

        if current_ref in visited:
            raise ValueError(
                f"Circular DWARF type reference: {current_ref}"
            )

        visited.add(current_ref)

        die = die_index.get(current_ref)

        if die is None:
            break

        die_tag = get_die_tag(die)

        type_name = get_attribute_value(
            die,
            "DW_AT_name",
        )

        if type_name and result["type_name"] is None:
            result["type_name"] = type_name

        # ----------------------------------------------------
        # Array type
        # ----------------------------------------------------

        if die_tag == "DW_TAG_array_type":

            dimensions = parse_array_dimensions(die)

            result["array_dimensions"].extend(
                dimensions
            )

        # ----------------------------------------------------
        # Base type
        # ----------------------------------------------------

        if die_tag == "DW_TAG_base_type":

            result["base_type"] = type_name

            byte_size = parse_integer(
                get_attribute_value(
                    die,
                    "DW_AT_byte_size",
                )
            )

            encoding = parse_integer(
                get_attribute_value(
                    die,
                    "DW_AT_encoding",
                )
            )

            if byte_size is not None:
                # C28x: one addressable C byte is 16 bits.
                result["bit_width"] = byte_size * 16

            if encoding is not None:
                result["encoding"] = encoding

            break

        current_ref = get_attribute_value(
            die,
            "DW_AT_type",
        )

    return result


# ============================================================
# Variable parsing
# ============================================================

def parse_variables(
    die_index: dict[str, ET.Element],
) -> list[Variable]:

    variables = []

    for die_id, die in die_index.items():

        if get_die_tag(die) != "DW_TAG_variable":
            continue

        # ----------------------------------------------------
        # Ignore declarations
        # ----------------------------------------------------

        declaration = get_attribute_value(
            die,
            "DW_AT_declaration",
        )

        if declaration == "true":
            continue

        # ----------------------------------------------------
        # Read location
        # ----------------------------------------------------

        location = get_attribute_value(
            die,
            "DW_AT_location",
        )

        if location is None:
            continue

        match = re.search(
            r"DW_OP_addr\s+(0x[0-9a-fA-F]+)",
            location,
        )

        if match is None:
            continue

        address = int(match.group(1), 16)

        # ----------------------------------------------------
        # Read variable name
        # ----------------------------------------------------

        name = get_attribute_value(
            die,
            "DW_AT_name",
        )

        if not name:
            continue

        # ----------------------------------------------------
        # Read type reference
        # ----------------------------------------------------

        type_ref = get_attribute_value(
            die,
            "DW_AT_type",
        )

        if not type_ref:
            continue

        type_info = resolve_type(
            type_ref,
            die_index,
        )

        # ----------------------------------------------------
        # External attribute
        # ----------------------------------------------------

        external = (
            get_attribute_value(
                die,
                "DW_AT_external",
            ) == "true"
        )

        # ----------------------------------------------------
        # Array dimensions
        # ----------------------------------------------------

        dimensions = tuple(
            type_info["array_dimensions"]
        )

        array_size = None

        valid_dimensions = [
            dimension
            for dimension in dimensions
            if dimension is not None
        ]

        if (
            dimensions
            and len(valid_dimensions) == len(dimensions)
            and all(dimension > 0 for dimension in valid_dimensions)
        ):
            array_size = prod(valid_dimensions)

        # ----------------------------------------------------
        # Create variable
        # ----------------------------------------------------

        variables.append(
            Variable(
                name=name,
                address=address,
                type_ref=type_ref,
                type_name=type_info["type_name"],
                base_type=type_info["base_type"],
                bit_width=type_info["bit_width"],
                encoding=type_info["encoding"],
                array_dimensions=dimensions,
                array_size=array_size,
                external=external,
            )
        )

    return variables
