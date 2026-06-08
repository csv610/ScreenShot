import logging
from pathlib import Path
from unittest.mock import patch, MagicMock, call

import pytest
from PIL import Image

from screenshot import ScreenShot


class TestScreenShotInit:
    def test_default_init(self, mock_env):
        s = ScreenShot()
        assert s.delay == 3
        assert s.output.endswith("screenshot.png")
        assert "output" in s.output

    def test_custom_output(self, mock_env):
        s = ScreenShot(output="foo.png")
        assert "foo.png" in s.output

    def test_float_delay(self, mock_env):
        s = ScreenShot(delay=1.5)
        assert s.delay == 1.5

    def test_zero_delay(self, mock_env):
        s = ScreenShot(delay=0)
        assert s.delay == 0

    def test_negative_delay_raises(self):
        with pytest.raises(ValueError, match="Delay must be non-negative"):
            ScreenShot(delay=-1)

    def test_timestamp_added_to_filename(self, mock_env):
        with patch("screenshot.datetime") as mock_dt:
            mock_dt.now().strftime.return_value = "20260101_120000"
            s = ScreenShot(output="test.png", timestamp=True)
        assert "20260101_120000" in s.output

    def test_timestamp_with_jpg_extension(self, mock_env):
        with patch("screenshot.datetime") as mock_dt:
            mock_dt.now().strftime.return_value = "20260101_120000"
            s = ScreenShot(output="test.jpg", timestamp=True)
        assert "test_20260101_120000.jpg" in s.output

    def test_timestamp_with_multidot_extension(self, mock_env):
        with patch("screenshot.datetime") as mock_dt:
            mock_dt.now().strftime.return_value = "20260101_120000"
            s = ScreenShot(output="archive.tar.gz", timestamp=True)
        assert "archive.tar_20260101_120000.gz" in s.output


class TestScreenShotCaptureScreen:
    def test_successful_capture(self, screenshot_instance, mock_image):
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_screen()
        assert result is True
        mock_image.save.assert_called_once_with(screenshot_instance.output)

    def test_capture_failure_oserror(self, screenshot_instance):
        with patch("screenshot.ImageGrab.grab", side_effect=OSError("device busy")), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_screen()
        assert result is False

    def test_capture_failure_decompressionbomb(self, screenshot_instance):
        with patch("screenshot.ImageGrab.grab", side_effect=Image.DecompressionBombError("too big")), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_screen()
        assert result is False

    def test_delay_respected(self, screenshot_instance, mock_image):
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep") as mock_sleep:
            screenshot_instance.capture_screen()
        mock_sleep.assert_called_once_with(screenshot_instance.delay)


class TestScreenShotCaptureArea:
    def test_successful_area_capture(self, screenshot_instance, mock_image):
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_area(10, 20, 100, 200)
        assert result is True
        mock_image.save.assert_called_once_with(screenshot_instance.output)

    def test_bbox_passed_to_grab(self, screenshot_instance, mock_image):
        with patch("screenshot.ImageGrab.grab", return_value=mock_image) as mock_grab, \
             patch("screenshot.time.sleep"):
            screenshot_instance.capture_area(10, 20, 100, 200)
        mock_grab.assert_called_once_with(bbox=(10, 20, 100, 200))

    def test_area_capture_failure(self, screenshot_instance):
        with patch("screenshot.ImageGrab.grab", side_effect=OSError("fail")), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_area(0, 0, 10, 10)
        assert result is False

    def test_invalid_x_coordinates_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="x1"):
            screenshot_instance.capture_area(100, 0, 10, 10)

    def test_invalid_y_coordinates_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="y1"):
            screenshot_instance.capture_area(0, 200, 10, 100)

    def test_negative_coordinates_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="non-negative"):
            screenshot_instance.capture_area(-1, 0, 10, 10)

    def test_zero_size_area_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="x1"):
            screenshot_instance.capture_area(0, 0, 0, 10)


class TestScreenShotCaptureInterval:
    def test_successful_interval(self, mock_env, mock_image):
        time_values = [0, 0.01, 0.1, 0.2, 0.5, 0.6, 0.7, 1.1]
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"), \
             patch("screenshot.time.time", side_effect=time_values):
            s = ScreenShot(output="interval.png")
            result = s.capture_interval(interval=0.5, time_limit=1)
        assert result is True
        assert mock_image.save.call_count == 2

    def test_interval_unique_filenames(self, mock_env, mock_image):
        time_values = [0, 0.01, 0.1, 0.2, 0.5, 0.6, 0.7, 1.1]
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"), \
             patch("screenshot.time.time", side_effect=time_values):
            s = ScreenShot(output="interval.png")
            s.capture_interval(interval=0.5, time_limit=1)
        calls = mock_image.save.call_args_list
        assert len(calls) == 2
        assert calls[0].args[0].endswith("_0001.png")
        assert calls[1].args[0].endswith("_0002.png")

    def test_interval_capture_failure(self, screenshot_instance):
        with patch("screenshot.ImageGrab.grab", side_effect=OSError("fail")), \
             patch("screenshot.time.sleep"):
            result = screenshot_instance.capture_interval(interval=1, time_limit=5)
        assert result is False

    def test_invalid_interval_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="Interval must be positive"):
            screenshot_instance.capture_interval(interval=0, time_limit=5)

    def test_invalid_time_limit_raises(self, screenshot_instance):
        with pytest.raises(ValueError, match="Time limit must be positive"):
            screenshot_instance.capture_interval(interval=1, time_limit=0)

    def test_near_zero_positive_time_limit(self, mock_env, mock_image):
        time_values = [0, 0.0005, 0.001, 0.002, 10]
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"), \
             patch("screenshot.time.time", side_effect=time_values):
            s = ScreenShot(output="test.png")
            result = s.capture_interval(interval=0.001, time_limit=0.001)
        assert result is True
        assert mock_image.save.call_count == 1


class TestScreenShotLogger:
    def test_logger_exists(self):
        import screenshot
        assert hasattr(screenshot, "logger")
        assert screenshot.logger.level == logging.NOTSET

    def test_usage_messages_logged_at_info(self, screenshot_instance, mock_image, caplog):
        caplog.set_level(logging.INFO)
        with patch("screenshot.ImageGrab.grab", return_value=mock_image), \
             patch("screenshot.time.sleep"):
            screenshot_instance.capture_screen()
        assert "screenshot saved as" in caplog.text

    def test_error_logged_to_logger(self, screenshot_instance, caplog):
        caplog.set_level(logging.ERROR)
        with patch("screenshot.ImageGrab.grab", side_effect=OSError("epic fail")), \
             patch("screenshot.time.sleep"):
            screenshot_instance.capture_screen()
        assert "epic fail" in caplog.text or "IO error" in caplog.text


class TestScreenShotPrivateMethods:
    def test_generate_filename_no_timestamp(self):
        result = ScreenShot._generate_filename("test.png", False)
        assert result == str(Path("output") / "test.png")

    def test_generate_filename_already_in_subdir(self):
        result = ScreenShot._generate_filename("sub/test.png", False)
        assert result == str(Path("sub/test.png"))

    def test_generate_filename_no_extension(self):
        result = ScreenShot._generate_filename("test", False)
        assert result == str(Path("output") / "test")

    def test_generate_unique_interval_filename(self):
        result = ScreenShot._generate_unique_interval_filename(
            str(Path("output") / "shot.png"), 1
        )
        expected = str(Path("output") / "shot_0001.png")
        assert result == expected

    def test_generate_unique_interval_filename_large_index(self):
        result = ScreenShot._generate_unique_interval_filename("shot.png", 9999)
        assert result == "shot_9999.png"

    def test_validate_coordinates_valid(self):
        ScreenShot._validate_coordinates(0, 0, 100, 200)

    def test_validate_coordinates_zero_all(self):
        with pytest.raises(ValueError, match="must be less than"):
            ScreenShot._validate_coordinates(0, 0, 0, 0)

    def test_validate_coordinates_invalid_type(self):
        with pytest.raises(ValueError):
            ScreenShot._validate_coordinates("a", 0, 100, 200)

    def test_validate_delay_valid_float(self):
        ScreenShot._validate_delay(2.5)

    def test_validate_delay_negative_float(self):
        with pytest.raises(ValueError, match="non-negative"):
            ScreenShot._validate_delay(-0.1)

    def test_check_platform_support_darwin(self):
        with patch("screenshot.platform.system", return_value="Darwin"):
            ScreenShot._check_platform_support()

    def test_check_platform_support_windows(self):
        with patch("screenshot.platform.system", return_value="Windows"):
            ScreenShot._check_platform_support()

    def test_check_platform_support_linux(self):
        with patch("screenshot.platform.system", return_value="Linux"):
            with pytest.raises(RuntimeError, match="not supported on Linux"):
                ScreenShot._check_platform_support()
