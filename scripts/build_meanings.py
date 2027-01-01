"""Turn every product into numbers that stand for its meaning. 10 to 25 minutes, only once.

    python scripts/build_meanings.py          what the shop needs
    python scripts/build_meanings.py --all    also the second text, for scripts/try_meanings.py

You can stop it with Ctrl+C. Started again, it goes on where it stopped.
"""

import sys
import time

from _start import connect_to_shop, load_model

from searchlight import meaning

conn = connect_to_shop()
titles = {"name": "name and kind", "text": "name, kind and description"}
for recipe in meaning.RECIPES if "--all" in sys.argv else [meaning.RECIPE]:
    title = titles[recipe]
    print(f'Products by "{title}" ...', flush=True)
    start, line = time.perf_counter(), ""
    try:
        for done, number in meaning.build(conn, load_model, meaning.MODEL, recipe):
            left = (time.perf_counter() - start) / done * (number - done)
            line = f"  {done:,} of {number:,}   about {left / 60:.0f} min left"
            # On a screen, the same line is written again and again.
            print(f"\r{line:<60}", end="", flush=True) if sys.stdout.isatty() else None
    except KeyboardInterrupt:
        sys.exit("\nStopped. What is done is saved. Start again to go on.")
    print(f"\r{'  Ready.':<60}")
conn.execute("ANALYZE meanings")
