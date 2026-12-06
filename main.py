"""
Focus Trainer: the realtime driver-alertness monitor.

    python main.py                          live from the Attys board (Linux)
    python main.py signal/attys-test.tsv    replay a recording, no board needed

The other options (--mute, --test, --report FILE.tsv, --sound-check) are listed
in README.md.
"""
from focus.realtime.drive import main

if __name__ == "__main__":
    main()
