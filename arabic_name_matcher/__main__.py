"""python -m arabic_name_matcher "Rachid Benali" "Rashid Bin Ali" """

import sys

from . import compare


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        sys.exit('Usage: python -m arabic_name_matcher "First name" "Second name"')
    result = compare(sys.argv[1], sys.argv[2])
    print("Possible match, a person should check" if result.match else "Probably different names")
    print(f"Score: {result.score:.2f}")
    for reason in result.reasons:
        print(f"- {reason}")


if __name__ == "__main__":
    main()