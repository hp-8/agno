import logging
from unittest.mock import Mock, patch

import pytest

from agno.utils import log as log_module
from agno.utils.log import AgnoLogger, configure_agno_logging


def test_configure_agno_logging_sets_global_logger():
    """Test that configure_agno_logging can set the global logger."""
    mock_logger = Mock()
    original_logger = log_module.logger

    try:
        # Configure Agno to use the custom logger and assert it works
        configure_agno_logging(custom_default_logger=mock_logger)
        assert log_module.logger is mock_logger

        # Import our general log_info, call it and assert it used our custom logger
        from agno.utils.log import log_info

        log_info("Test message")

        mock_logger.info.assert_called_once_with("Test message")

    finally:
        log_module.logger = original_logger


def test_configure_agno_logging_sets_specialized_loggers():
    """Test that configure_agno_logging can set agent_logger, team_logger, and workflow_logger."""
    mock_agent_logger = Mock()
    mock_team_logger = Mock()
    mock_workflow_logger = Mock()

    original_agent_logger = log_module.agent_logger
    original_team_logger = log_module.team_logger
    original_workflow_logger = log_module.workflow_logger

    try:
        configure_agno_logging(
            custom_agent_logger=mock_agent_logger,
            custom_team_logger=mock_team_logger,
            custom_workflow_logger=mock_workflow_logger,
        )
        assert log_module.agent_logger is mock_agent_logger
        assert log_module.team_logger is mock_team_logger
        assert log_module.workflow_logger is mock_workflow_logger

    finally:
        log_module.agent_logger = original_agent_logger
        log_module.team_logger = original_team_logger
        log_module.workflow_logger = original_workflow_logger


@pytest.fixture
def default_logger(caplog):
    """Route log_info/log_debug through a fresh AgnoLogger whose records caplog can see."""
    test_logger = AgnoLogger("agno.test_format_args")
    test_logger.setLevel(logging.DEBUG)
    test_logger.addHandler(caplog.handler)
    originals = (log_module.logger, log_module.debug_on, log_module.debug_level)
    log_module.logger = test_logger
    log_module.debug_on = True
    log_module.debug_level = 1
    try:
        yield test_logger
    finally:
        log_module.logger, log_module.debug_on, log_module.debug_level = originals
        test_logger.removeHandler(caplog.handler)


def test_agno_logger_info_and_debug_forward_format_args(default_logger, caplog):
    default_logger.info("hello %s", "world")
    default_logger.debug("n=%d", 1)
    default_logger.info("a=%s b=%s", 1, 2)

    assert [r.getMessage() for r in caplog.records] == ["hello world", "n=1", "a=1 b=2"]


def test_log_info_and_log_debug_forward_format_args(default_logger, caplog):
    log_module.log_info("hello %s", "world")
    log_module.log_debug("n=%d", 1)
    log_module.log_info("a=%s b=%s", 1, 2)
    # Three args used to be bound to center, symbol and log_level, which dropped the message.
    log_module.log_debug("x=%s y=%s z=%s", 1, 2, 3)

    assert [r.getMessage() for r in caplog.records] == ["hello world", "n=1", "a=1 b=2", "x=1 y=2 z=3"]


def test_center_and_symbol_keywords_still_decorate(default_logger, caplog):
    with patch.object(log_module, "center_header", side_effect=lambda msg, symbol: f"{symbol}{msg}{symbol}"):
        log_module.log_info("title", center=True, symbol="=")
        default_logger.info("title", center=True)
        log_module.log_debug("debug title", center=True, symbol="-")

    assert [r.getMessage() for r in caplog.records] == ["=title=", "*title*", "-debug title-"]


def test_log_debug_respects_log_level_keyword(default_logger, caplog):
    log_module.log_debug("level two", log_level=2)
    assert caplog.records == []

    log_module.debug_level = 2
    log_module.log_debug("level two", log_level=2)
    assert [r.getMessage() for r in caplog.records] == ["level two"]


def test_custom_logger_receives_format_args():
    mock_logger = Mock()
    original_logger = log_module.logger
    try:
        configure_agno_logging(custom_default_logger=mock_logger)
        log_module.log_info("hello %s", "world")
        mock_logger.info.assert_called_once_with("hello %s", "world")
    finally:
        log_module.logger = original_logger
