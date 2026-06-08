from unittest.mock import patch, MagicMock
from collections.abc import Generator

import pytest

from screenshot import ScreenShot


@pytest.fixture
def mock_env() -> Generator[dict[str, MagicMock], None, None]:
    """Mock platform support and output folder creation for all tests."""
    mocks = {}
    with patch("screenshot.ScreenShot._check_platform_support") as m1, \
         patch("screenshot.ScreenShot._ensure_output_folder_exists") as m2:
        mocks["check_platform"] = m1
        mocks["ensure_folder"] = m2
        yield mocks


@pytest.fixture
def screenshot_instance(mock_env: dict[str, MagicMock]) -> ScreenShot:
    """Create a ScreenShot instance with all environment mocks active."""
    return ScreenShot()


@pytest.fixture
def mock_image() -> MagicMock:
    """Create a mock PIL Image."""
    return MagicMock()
