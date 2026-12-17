
import xml.etree.ElementTree as ET

from config import INPUT_OUT
from ofd import start_ofd


def test_ofd_stream():
    """
    Test OFD2000 XML output through stdout.
    No intermediate XML file is generated.
    """

    process = start_ofd(INPUT_OUT)

    if process.stdout is None:
        process.kill()
        raise RuntimeError("Failed to capture OFD2000 stdout")

    # ========================================================
    # Statistics
    # ========================================================

    die_count = 0
    variable_count = 0
    root_name = None

    declaration_count = 0
    external_count = 0

    no_location_count = 0
    address_count = 0
    register_count = 0
    other_location_count = 0

    no_type_count = 0
    type_count = 0
    address_type_count = 0

    try:
        for event, elem in ET.iterparse(
            process.stdout,
            events=("start", "end"),
        ):
            tag_name = elem.tag.split("}")[-1]

            if event == "start" and root_name is None:
                root_name = tag_name

            if event != "end" or tag_name != "die":
                continue

            die_count += 1

            die_tag = None

            for child in elem:
                child_name = child.tag.split("}")[-1]

                if child_name == "tag":
                    die_tag = child.text
                    break

            if die_tag == "DW_TAG_variable":
                variable_count += 1

                # --------------------------------------------
                # Extract variable attributes
                # --------------------------------------------

                attributes = {}

                for child in elem:
                    if child.tag.split("}")[-1] != "attribute":
                        continue

                    attr_name = None
                    attr_value = None

                    for item in child:
                        item_name = item.tag.split("}")[-1]

                        if item_name == "type":
                            attr_name = item.text

                        elif item_name == "value":
                            for value_item in item:
                                value_name = (
                                    value_item.tag.split("}")[-1]
                                )

                                if value_name == "ref":
                                    attr_value = value_item.get("idref")
                                else:
                                    attr_value = value_item.text

                    if attr_name is not None:
                        attributes[attr_name] = attr_value

                # --------------------------------------------
                # Read important attributes
                # --------------------------------------------

                location = attributes.get("DW_AT_location")
                external = attributes.get("DW_AT_external")
                declaration = attributes.get("DW_AT_declaration")
                type_ref = attributes.get("DW_AT_type")

                # --------------------------------------------
                # Count declaration / external
                # --------------------------------------------

                if declaration == "true":
                    declaration_count += 1

                if external == "true":
                    external_count += 1

                # --------------------------------------------
                # Count location expressions
                # --------------------------------------------

                if location is None:
                    no_location_count += 1

                elif location.startswith("DW_OP_addr"):
                    address_count += 1

                elif location.startswith("DW_OP_reg"):
                    register_count += 1

                else:
                    other_location_count += 1

                # --------------------------------------------
                # Count type references
                # --------------------------------------------

                if type_ref is None:
                    no_type_count += 1
                else:
                    type_count += 1

                if (
                    location is not None
                    and location.startswith("DW_OP_addr")
                    and type_ref is not None
                ):
                    address_type_count += 1

            # Release processed DIE
            elem.clear()

    finally:
        process.stdout.close()

    return_code = process.wait()

    # ========================================================
    # Print statistics
    # ========================================================

    print()
    print("========== OFD Statistics ==========")

    print(f"Root element  : {root_name}")
    print(f"DWARF DIEs    : {die_count}")
    print(f"Variables     : {variable_count}")

    print("------------------------------------")

    print(f"Declarations  : {declaration_count}")
    print(f"External      : {external_count}")

    print("------------------------------------")

    print(f"No location   : {no_location_count}")
    print(f"DW_OP_addr    : {address_count}")
    print(f"DW_OP_reg     : {register_count}")
    print(f"Other location: {other_location_count}")

    print("------------------------------------")

    print(f"No type       : {no_type_count}")
    print(f"Has type      : {type_count}")
    print(f"Addr + type   : {address_type_count}")

    print("------------------------------------")

    print(f"Return code   : {return_code}")
    print("====================================")

    if return_code != 0:
        raise RuntimeError(
            f"OFD2000 failed with code {return_code}"
        )


if __name__ == "__main__":
    test_ofd_stream()
