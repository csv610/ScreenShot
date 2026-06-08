import logging
import platform
import time
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageGrab

logger = logging.getLogger(__name__)


class ScreenShot:
    """Captures full-screen, region-based, or interval screenshots."""

    def __init__(self, output: str = "screenshot.png", delay: float = 3, timestamp: bool = False) -> None:
        self._validate_delay(delay)
        self.output = self._generate_filename(output, timestamp)
        self.delay = delay
        self._check_platform_support()
        self._ensure_output_folder_exists()

    # ===== Public Methods =====

    def capture_screen(self) -> bool:
        """Capture the entire screen after a delay."""
        try:
            logger.info("Waiting %s seconds before capturing the full screen...", self.delay)
            time.sleep(self.delay)

            screenshot = ImageGrab.grab()
            screenshot.save(self.output)
            logger.info("Full-screen screenshot saved as %s", self.output)
            return True
        except OSError as e:
            logger.error("IO error capturing full screen: %s", e)
            return False
        except Image.DecompressionBombError as e:
            logger.error("Image too large to capture: %s", e)
            return False

    def capture_area(self, x1: int, y1: int, x2: int, y2: int) -> bool:
        """Capture a specific screen region after a delay.

        :raises ValueError: If coordinates are invalid.
        """
        self._validate_coordinates(x1, y1, x2, y2)

        try:
            logger.info("Waiting %s seconds before capturing the selected area...", self.delay)
            time.sleep(self.delay)

            screenshot = ImageGrab.grab(bbox=(x1, y1, x2, y2))
            screenshot.save(self.output)
            logger.info("Selected area screenshot saved as %s", self.output)
            return True
        except OSError as e:
            logger.error("IO error capturing area: %s", e)
            return False
        except Image.DecompressionBombError as e:
            logger.error("Image too large to capture: %s", e)
            return False

    def capture_interval(self, interval: float, time_limit: float) -> bool:
        """Capture screenshots at regular intervals for a specified duration.

        :raises ValueError: If interval or time_limit are invalid.
        """
        self._validate_interval(interval)
        self._validate_time_limit(time_limit)

        try:
            logger.info("Waiting %s seconds before starting interval capture...", self.delay)
            time.sleep(self.delay)

            start_time = time.time()
            screenshot_count = 0

            logger.info("Starting interval capture: %ss interval, %ss duration", interval, time_limit)

            while time.time() - start_time < time_limit:
                screenshot_count += 1
                output_path = self._generate_unique_interval_filename(self.output, screenshot_count)

                screenshot = ImageGrab.grab()
                screenshot.save(output_path)
                elapsed = time.time() - start_time
                logger.info(
                    "Screenshot #%s saved as %s (elapsed: %.1fs)",
                    screenshot_count, output_path, elapsed,
                )

                remaining_time = time_limit - (time.time() - start_time)
                if remaining_time > 0:
                    time.sleep(min(interval, remaining_time))

            logger.info("Interval capture completed: %s screenshots saved", screenshot_count)
            return True
        except OSError as e:
            logger.error("IO error during interval capture: %s", e)
            return False
        except Image.DecompressionBombError as e:
            logger.error("Image too large to capture: %s", e)
            return False

    # ===== Private Helper Methods =====

    @staticmethod
    def _check_platform_support() -> None:
        """Verify the current platform is supported (Windows or macOS)."""
        supported_platforms = ("Windows", "Darwin")
        current_platform = platform.system()
        if current_platform not in supported_platforms:
            raise RuntimeError(
                f"Screenshot capture is not supported on {current_platform}. "
                f"Supported platforms: {', '.join(supported_platforms)}"
            )

    @staticmethod
    def _generate_filename(base_name: str, add_timestamp: bool) -> str:
        """Generate a filename with optional timestamp, placed in the output folder."""
        path = Path(base_name)
        if add_timestamp:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = Path(f"{path.stem}_{timestamp}{path.suffix}")

        if path.parent == Path("."):
            path = Path("output") / path

        return str(path)

    @staticmethod
    def _generate_unique_interval_filename(base_output: str, index: int) -> str:
        """Generate a sequential filename for interval captures."""
        output_path = Path(base_output)
        unique_filename = f"{output_path.stem}_{index:04d}{output_path.suffix}"
        return str(output_path.parent / unique_filename)

    def _ensure_output_folder_exists(self) -> None:
        """Create the output directory if it doesn't exist."""
        Path(self.output).parent.mkdir(parents=True, exist_ok=True)

    # ===== Validation Methods =====

    @staticmethod
    def _validate_delay(delay: float) -> None:
        """Validate that delay is non-negative."""
        if delay < 0:
            raise ValueError(f"Delay must be non-negative, got {delay}")

    @staticmethod
    def _validate_interval(interval: float) -> None:
        """Validate that interval is positive."""
        if interval <= 0:
            raise ValueError(f"Interval must be positive, got {interval}")

    @staticmethod
    def _validate_time_limit(time_limit: float) -> None:
        """Validate that time_limit is positive."""
        if time_limit <= 0:
            raise ValueError(f"Time limit must be positive, got {time_limit}")

    @staticmethod
    def _validate_coordinates(x1: int, y1: int, x2: int, y2: int) -> None:
        """Validate screenshot region coordinates.

        :raises ValueError: If coordinates are invalid.
        """
        if not all(isinstance(coord, int) for coord in (x1, y1, x2, y2)):
            raise ValueError("All coordinates must be integers")
        if x1 >= x2:
            raise ValueError(f"x1 ({x1}) must be less than x2 ({x2})")
        if y1 >= y2:
            raise ValueError(f"y1 ({y1}) must be less than y2 ({y2})")
        if any(coord < 0 for coord in (x1, y1, x2, y2)):
            raise ValueError("Coordinates must be non-negative")
