"""
cli.py — Command-line interface for File Organizer Pro.

Usage:
  python cli.py --dir /path/to/folder                    # Organize by extension
  python cli.py --dir /path/to/folder --mode date        # Organize by date
  python cli.py --dir /path/to/folder --mode size        # Organize by size
  python cli.py --dir /path/to/folder --preview          # Preview only
  python cli.py --dir /path/to/folder --recursive        # Include subdirectories
  python cli.py --dir /path/to/folder --undo             # Undo last operation
"""

import os
import sys
import argparse

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from organizer import FileOrganizer


def print_banner():
    """Print the application banner."""
    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║           📁  File Organizer Pro  📁            ║")
    print("║          CLI — Organize files smartly            ║")
    print("╚══════════════════════════════════════════════════╝")
    print()


def print_preview(moves):
    """Display a formatted preview of planned moves."""
    if not moves:
        print("  ℹ  No files found to organize.\n")
        return

    print(f"  {'─' * 50}")
    print(f"  PREVIEW — {len(moves)} file(s) will be organized")
    print(f"  {'─' * 50}\n")

    # Group by category
    categories = {}
    for m in moves:
        categories.setdefault(m["category"], []).append(m)

    for cat, files in sorted(categories.items()):
        print(f"  📂 {cat}/  ({len(files)} file{'s' if len(files) > 1 else ''})")
        for f in files:
            name = os.path.basename(f["source"])
            print(f"     ├─ {name}  ({f['size']})")
        print()

    print(f"  {'─' * 50}")
    print(f"  Total: {len(moves)} files → {len(categories)} categories\n")


def print_summary(summary):
    """Display a formatted summary after organizing."""
    print(f"\n  {'═' * 50}")
    print(f"  ✅  ORGANIZATION COMPLETE")
    print(f"  {'═' * 50}")
    print(f"  Files moved  :  {summary['moved']}")
    print(f"  Skipped      :  {summary['skipped']}")
    print(f"  Errors       :  {summary['errors']}")
    print(f"  {'═' * 50}\n")


def print_undo_result(result):
    """Display a formatted summary after undoing."""
    print(f"\n  {'═' * 50}")
    print(f"  ↩  UNDO COMPLETE")
    print(f"  {'═' * 50}")
    print(f"  Restored : {result['restored']}")
    print(f"  Errors   : {result['errors']}")
    print(f"  {'═' * 50}\n")


def progress_bar(current, total):
    """Display a simple progress bar in the terminal."""
    width = 40
    filled = int(width * current / total) if total else width
    bar = "█" * filled + "░" * (width - filled)
    pct = (current / total * 100) if total else 100
    print(f"\r  [{bar}] {pct:5.1f}%  ({current}/{total})", end="", flush=True)
    if current == total:
        print()  # Newline when done


def main():
    """Parse arguments and run the organizer."""
    parser = argparse.ArgumentParser(
        prog="file-organizer-pro",
        description="📁 File Organizer Pro — Organize files by type, date, or size.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py --dir ~/Downloads\n"
            "  python cli.py --dir ~/Downloads --mode date --recursive\n"
            "  python cli.py --dir ~/Downloads --preview\n"
            "  python cli.py --dir ~/Downloads --undo\n"
        ),
    )

    parser.add_argument(
        "--dir", "-d", required=True,
        help="Path to the directory to organize",
    )
    parser.add_argument(
        "--mode", "-m", choices=["extension", "date", "size"],
        default="extension",
        help="Organization mode (default: extension)",
    )
    parser.add_argument(
        "--recursive", "-r", action="store_true",
        help="Scan subdirectories recursively",
    )
    parser.add_argument(
        "--preview", "-p", action="store_true",
        help="Preview changes without moving files",
    )
    parser.add_argument(
        "--undo", "-u", action="store_true",
        help="Undo the last organize operation",
    )

    args = parser.parse_args()

    print_banner()

    # Validate directory
    directory = os.path.expanduser(args.dir)
    if not os.path.isdir(directory):
        print(f"  ❌ Error: '{directory}' is not a valid directory.\n")
        sys.exit(1)

    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    organizer = FileOrganizer(directory, recursive=args.recursive, log_dir=log_dir)

    try:
        if args.undo:
            # ── Undo ──
            print("  ↩  Undoing last operation…\n")
            result = organizer.undo(progress_callback=progress_bar)
            print_undo_result(result)

        elif args.preview:
            # ── Preview ──
            print(f"  👁  Preview (mode: {args.mode}, recursive: {args.recursive})\n")
            moves = organizer.preview(mode=args.mode)
            print_preview(moves)

        else:
            # ── Organize ──
            print(f"  ✨  Organizing (mode: {args.mode}, recursive: {args.recursive})\n")
            summary = organizer.organize(mode=args.mode, progress_callback=progress_bar)
            print_summary(summary)

    except FileNotFoundError as e:
        print(f"  ❌ {e}\n")
        sys.exit(1)
    except PermissionError as e:
        print(f"  ❌ Permission denied: {e}\n")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n  ⚠ Operation cancelled by user.\n")
        sys.exit(130)


if __name__ == "__main__":
    main()
