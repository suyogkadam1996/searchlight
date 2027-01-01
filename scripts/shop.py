"""Look around in the shop.

    python scripts/shop.py                 all departments
    python scripts/shop.py "Lighting"      everything in one department, with examples
"""

import sys

from _start import connect_to_shop

from searchlight import catalogue

conn = connect_to_shop()
wanted = " ".join(sys.argv[1:]).strip()
if not wanted:
    print("\nWHAT THE SHOP SELLS\n")
    small = 0
    for department, number, kinds in catalogue.departments(conn):
        if number < 100:
            small += number
            continue
        print(f"{number:>7,}  {department}")
        if kinds:
            print(f"         {', '.join(kinds)}")
    print(f"{small:>7,}  in many small departments")
    print('\nLook inside one:  python scripts/shop.py "Lighting"')
else:
    kinds = catalogue.kinds(conn, wanted)
    if not kinds:
        sys.exit(f'There is no department "{wanted}". See all: python scripts/shop.py')
    print(f"\n{wanted.upper()}\n")
    for kind, number, example in kinds[:30]:
        print(f"{number:>6,}  {kind:<42.42}  e.g. {example:.60}")
    if len(kinds) > 30:
        print(f"        ... and {len(kinds) - 30} more kinds")
