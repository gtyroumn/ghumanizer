"""GHumanizer — offline text paraphraser / humanizer for Ukrainian, Russian and English.

Run:  python main.py
      GHumanizer.exe --uninstall [--quiet]   remove the installed app
      GHumanizer.exe --selftest <file>       check the engine (used by the build)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> int:
    args = sys.argv[1:]
    if "--uninstall" in args:
        from ui.uninstall import run_uninstall

        return run_uninstall(quiet="--quiet" in args)
    if "--selftest" in args:
        from ui.uninstall import selftest

        return selftest(args[args.index("--selftest") + 1])
    from ui.app import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
