"""Command-line interface for ScreenShot.

Usage:
    python screenshot_cli.py [options]
    screenshot [options]          (if installed via pip)
"""

import argparse
import logging
import sys

from screenshot import ScreenShot

logger = logging.getLogger(__name__)


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        description="Capture screenshots of the screen with various options.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full-screen capture with default 3-second delay
  python screenshot_cli.py

  # Full-screen with custom output filename
  python screenshot_cli.py -o my_screenshot.png

  # Full-screen with no delay
  python screenshot_cli.py -d 0

  # Capture a specific region of the screen
  python screenshot_cli.py --x1 100 --y1 100 --x2 500 --y2 500

  # Capture screenshots at intervals (every 2 seconds for 10 seconds)
  python screenshot_cli.py -i 2 -l 10

  # Add timestamp to filename to avoid overwriting
  python screenshot_cli.py -t

  # Combine options: full-screen with timestamp, custom delay and output
  python screenshot_cli.py -o myshot.png -d 1 -t

  # Region capture with timestamp and custom delay
  python screenshot_cli.py --x1 0 --y1 0 --x2 1920 --y2 1080 -d 1 -t
        """,
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        default="screenshot.png",
        help="Output file name (default: screenshot.png). Saves to output/ folder.",
    )

    parser.add_argument(
        "-d", "--delay",
        type=float,
        default=3,
        help="Time in seconds to wait before capturing (default: 3 seconds).",
    )

    parser.add_argument(
        "-t", "--timestamp",
        action="store_true",
        help="Append timestamp to the output filename to avoid overwriting.",
    )

    parser.add_argument("--x1", type=int, help="Top-left X coordinate (for region capture).")
    parser.add_argument("--y1", type=int, help="Top-left Y coordinate (for region capture).")
    parser.add_argument("--x2", type=int, help="Bottom-right X coordinate (for region capture).")
    parser.add_argument("--y2", type=int, help="Bottom-right Y coordinate (for region capture).")

    parser.add_argument(
        "-i", "--interval",
        type=float,
        help="Interval in seconds between screenshots (for interval capture).",
    )
    parser.add_argument(
        "-l", "--time-limit",
        type=float,
        help="Total duration in seconds for interval capture.",
    )

    return parser


def validate_arguments(args: argparse.Namespace) -> None:
    """Validate argument combinations.

    :raises ValueError: If required paired arguments are incomplete.
    """
    coords = (args.x1, args.y1, args.x2, args.y2)
    has_interval = args.interval is not None
    has_time_limit = args.time_limit is not None

    if has_interval or has_time_limit:
        if not (has_interval and has_time_limit):
            raise ValueError("Both --interval and --time-limit must be provided for interval capture.")

    if any(c is not None for c in coords):
        if not all(c is not None for c in coords):
            raise ValueError("All coordinates (--x1, --y1, --x2, --y2) must be provided for region capture.")


def determine_capture_type(args: argparse.Namespace) -> str:
    """Determine which type of capture to perform based on parsed arguments."""
    if args.interval is not None or args.time_limit is not None:
        return "interval"
    if all(c is not None for c in (args.x1, args.y1, args.x2, args.y2)):
        return "region"
    return "fullscreen"


def main() -> int:
    """Execute the screenshot CLI. Returns exit code (0 success, 1 failure)."""
    parser = create_parser()
    args = parser.parse_args()

    try:
        validate_arguments(args)

        screenshot = ScreenShot(
            output=args.output,
            delay=args.delay,
            timestamp=args.timestamp,
        )

        capture_type = determine_capture_type(args)

        if capture_type == "interval":
            success = screenshot.capture_interval(args.interval, args.time_limit)
        elif capture_type == "region":
            success = screenshot.capture_area(args.x1, args.y1, args.x2, args.y2)
        else:
            success = screenshot.capture_screen()

        return 0 if success else 1

    except (ValueError, RuntimeError) as e:
        logger.error("%s", e)
        return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
