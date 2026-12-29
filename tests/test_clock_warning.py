"""Check the detector display without starting a thread or connecting hardware."""

from unittest.mock import Mock

import pytest

from ansto_radon_monitor.configuration import DetectorConfig
from ansto_radon_monitor.scheduler_threads import DataLoggerThread


@pytest.fixture
def logger():
    thread = DataLoggerThread(DetectorConfig(name="Test"), datastore=Mock(tables=[]))
    thread.increment_datalogger_clock = Mock()
    return thread


@pytest.mark.parametrize("offset, direction", [(75, "ahead of"), (-75, "behind")])
def test_large_offset_warns_until_next_good_check(logger, offset, direction):
    logger.get_clock_offset = Mock(side_effect=[(offset, None), (0.5, None)])
    normal = logger.html_current_status()
    assert "Clock warning" not in normal

    logger.synchronise_clock(check_ntp_sync=False)
    warning = logger.html_current_status()
    assert "Clock warning" in warning
    assert f"75.0 s {direction} PC" in warning

    # A skipped check cannot confirm that the clocks are back in sync.
    logger._datastore.get_state.return_value = None
    logger.synchronise_clock()
    assert logger.html_current_status() == warning

    logger.synchronise_clock(check_ntp_sync=False)
    assert logger.html_current_status() == normal
    logger.increment_datalogger_clock.assert_not_called()


@pytest.mark.parametrize("residual, warn", [(0.2, False), (-1, True)])
def test_warning_uses_offset_after_adjustment(logger, residual, warn):
    logger.get_clock_offset = Mock(side_effect=[(60, None), (residual, None)])
    logger.synchronise_clock(check_ntp_sync=False)

    logger.increment_datalogger_clock.assert_called_once_with(-60)
    html = logger.html_current_status()
    assert ("Clock warning" in html) == warn
    if warn:
        assert "1.0 s behind PC" in html
