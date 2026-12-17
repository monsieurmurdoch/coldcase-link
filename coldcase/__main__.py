"""Run with python3 -m coldcase from the repository root."""
import argparse
from pathlib import Path

from .research import monitor


def main():
    p = argparse.ArgumentParser(description="Prepare a private, local evidence review.")
    p.add_argument("mode", choices=["demo", "review", "watch"])
    p.add_argument("manifest", nargs="?", type=Path)
    p.add_argument("--out", type=Path, default=Path("private"))
    p.add_argument("--online", action="store_true", help="permit listed HTTPS feeds")
    p.add_argument("--seconds", type=int, help="watch refresh period")
    args = p.parse_args()
    if args.mode == "demo":
        if args.manifest or args.online:
            p.error("demo runs only the offline fictional example")
        args.manifest = Path(__file__).resolve().parents[1] / "example/manifest.json"
        args.out = args.out / "demo"
    if not args.manifest:
        p.error("specify the JSON manifest")
    seconds = args.seconds if args.seconds is not None else (3600 if args.online else 30)
    if args.mode == "watch" and seconds <= 0:
        p.error("watch requires a positive refresh period")
    try:
        monitor(args.manifest, args.out, seconds if args.mode == "watch" else 0, args.online)
    except KeyboardInterrupt:
        return
    except (KeyError, ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
