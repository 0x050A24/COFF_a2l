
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

    die_count = 0
    variable_count = 0
    root_name = None

    try:
        for event, elem in ET.iterparse(
            process.stdout,
            events=("start", "end"),
        ):
            tag_name = elem.tag.split("}")[-1]

            if event == "start" and root_name is None:
                root_name = tag_name

            if event == "end" and tag_name == "die":
                die_count += 1

                die_tag = None

                for child in elem:
                    child_name = child.tag.split("}")[-1]

                    if child_name == "tag":
                        die_tag = child.text
                        break

                if die_tag == "DW_TAG_variable":
                    variable_count += 1

                elem.clear()

    finally:
        process.stdout.close()

    return_code = process.wait()

    print()
    print("========== OFD Statistics ==========")
    print(f"Root element  : {root_name}")
    print(f"DWARF DIEs    : {die_count}")
    print(f"Variables     : {variable_count}")
    print(f"Return code   : {return_code}")
    print("====================================")

    if return_code != 0:
        raise RuntimeError(
            f"OFD2000 failed with code {return_code}"
        )


if __name__ == "__main__":
    test_ofd_stream()
