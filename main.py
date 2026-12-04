"""Place the finished broadsheet where the judge expects it.

The picture itself was drawn once, offline, and lives next to this file
as entry.png. When the entry runs, this program only has to put an exact
copy of that picture at /output/entry.png. It uses nothing but the Python
standard library, so it runs in a bare container with nothing installed.
"""

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")
DESTINATION = "/output/entry.png"


def main():
    # Copying is byte-identical by construction: two runs of this program
    # always write the same bytes the repository already holds.
    os.makedirs(os.path.dirname(DESTINATION), exist_ok=True)
    shutil.copyfile(SOURCE, DESTINATION)
    print("WROTE /output/entry.png")


if __name__ == "__main__":
    main()
