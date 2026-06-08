import argparse
import logging
import sys
from unittest.mock import patch, MagicMock

import pytest

from screenshot_cli import create_parser, validate_arguments, determine_capture_type, main


class TestCreateParser:
    def test_parser_creates_defaults(self):
        parser = create_parser()
        args = parser.parse_args([])
        assert args.output == "screenshot.png"
        assert args.delay == 3
        assert args.timestamp is False
        assert args.x1 is None
        assert args.interval is None
        assert args.time_limit is None

    def test_parser_short_options(self):
        parser = create_parser()
        args = parser.parse_args(["-o", "foo.png", "-d", "5", "-t"])
        assert args.output == "foo.png"
        assert args.delay == 5
        assert args.timestamp is True

    def test_parser_float_delay(self):
        parser = create_parser()
        args = parser.parse_args(["-d", "2.5"])
        assert args.delay == 2.5

    def test_parser_region_options(self):
        parser = create_parser()
        args = parser.parse_args(["--x1", "10", "--y1", "20", "--x2", "100", "--y2", "200"])
        assert args.x1 == 10
        assert args.y1 == 20
        assert args.x2 == 100
        assert args.y2 == 200

    def test_parser_interval_options(self):
        parser = create_parser()
        args = parser.parse_args(["-i", "2.5", "-l", "30"])
        assert args.interval == 2.5
        assert args.time_limit == 30

    def test_parser_negative_coordinates_allowed_by_parser(self):
        parser = create_parser()
        args = parser.parse_args(["--x1", "-10", "--y1", "0", "--x2", "100", "--y2", "200"])
        assert args.x1 == -10


class TestValidateArguments:
    def test_no_special_args_valid(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=None, time_limit=None)
        validate_arguments(args)

    def test_region_all_provided(self):
        args = argparse.Namespace(x1=0, y1=0, x2=100, y2=100, interval=None, time_limit=None)
        validate_arguments(args)

    def test_region_partial_raises(self):
        args = argparse.Namespace(x1=0, y1=None, x2=None, y2=None, interval=None, time_limit=None)
        with pytest.raises(ValueError, match="All coordinates"):
            validate_arguments(args)

    def test_region_all_none_valid(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=None, time_limit=None)
        validate_arguments(args)

    def test_interval_both_provided(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=1.0, time_limit=10.0)
        validate_arguments(args)

    def test_interval_only_interval_raises(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=1.0, time_limit=None)
        with pytest.raises(ValueError, match="Both --interval and --time-limit"):
            validate_arguments(args)

    def test_interval_only_time_limit_raises(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=None, time_limit=10.0)
        with pytest.raises(ValueError, match="Both --interval and --time-limit"):
            validate_arguments(args)


class TestDetermineCaptureType:
    def test_fullscreen_default(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=None, time_limit=None)
        assert determine_capture_type(args) == "fullscreen"

    def test_region(self):
        args = argparse.Namespace(x1=0, y1=0, x2=100, y2=100, interval=None, time_limit=None)
        assert determine_capture_type(args) == "region"

    def test_region_with_some_none_is_fullscreen(self):
        args = argparse.Namespace(x1=0, y1=None, x2=None, y2=None, interval=None, time_limit=None)
        assert determine_capture_type(args) == "fullscreen"

    def test_interval(self):
        args = argparse.Namespace(x1=None, y1=None, x2=None, y2=None, interval=1.0, time_limit=10.0)
        assert determine_capture_type(args) == "interval"

    def test_interval_takes_precedence_over_region(self):
        args = argparse.Namespace(x1=0, y1=0, x2=100, y2=100, interval=1.0, time_limit=10.0)
        assert determine_capture_type(args) == "interval"


class TestMain:
    def test_successful_fullscreen(self):
        test_args = ["screenshot_cli.py"]
        with patch.object(sys, "argv", test_args), \
             patch("screenshot_cli.ScreenShot") as MockShot:
            instance = MockShot.return_value
            instance.capture_screen.return_value = True
            result = main()
        assert result == 0
        instance.capture_screen.assert_called_once()

    def test_successful_region(self):
        test_args = ["screenshot_cli.py", "--x1", "0", "--y1", "0", "--x2", "100", "--y2", "200"]
        with patch.object(sys, "argv", test_args), \
             patch("screenshot_cli.ScreenShot") as MockShot:
            instance = MockShot.return_value
            instance.capture_area.return_value = True
            result = main()
        assert result == 0
        instance.capture_area.assert_called_once_with(0, 0, 100, 200)

    def test_successful_interval(self):
        test_args = ["screenshot_cli.py", "-i", "2", "-l", "30"]
        with patch.object(sys, "argv", test_args), \
             patch("screenshot_cli.ScreenShot") as MockShot:
            instance = MockShot.return_value
            instance.capture_interval.return_value = True
            result = main()
        assert result == 0
        instance.capture_interval.assert_called_once_with(2.0, 30.0)

    def test_failure_returns_one(self):
        test_args = ["screenshot_cli.py"]
        with patch.object(sys, "argv", test_args), \
             patch("screenshot_cli.ScreenShot") as MockShot:
            instance = MockShot.return_value
            instance.capture_screen.return_value = False
            result = main()
        assert result == 1

    def test_validation_error_returns_one(self):
        test_args = ["screenshot_cli.py", "--x1", "0"]
        with patch.object(sys, "argv", test_args):
            result = main()
        assert result == 1

    def test_runtime_error_returns_one(self):
        test_args = ["screenshot_cli.py"]
        with patch.object(sys, "argv", test_args), \
             patch("screenshot_cli.ScreenShot", side_effect=RuntimeError("boom")):
            result = main()
        assert result == 1
