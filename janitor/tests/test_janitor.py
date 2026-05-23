# ==============================================================================
# Unit Tests - NimbusKart Cloud Cost Hygiene & Automation Janitor
# Pytest Boilerplate Configurations
# ==============================================================================

import pytest
import sys
import os

# Append parent directory to sys.path to enable loading janitor modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import janitor
import constants


def test_constants_configuration():
    """Validates that application constants are correctly loaded."""
    assert janitor.constants.APP_NAME == "CloudCostJanitor"
    assert janitor.constants.DEFAULT_THRESHOLD_DAYS == 7
    assert isinstance(janitor.constants.EXEMPT_TAG_KEYS, list)


def test_janitor_dry_run_initialization(monkeypatch):
    """Validates that CloudCostJanitor instantiates correctly in dry-run mode."""
    # Mock boto3 Session initialization to avoid AWS network overhead
    class MockSession:
        def __init__(self, *args, **kwargs):
            pass
        def client(self, *args, **kwargs):
            return None

    monkeypatch.setattr("boto3.Session", MockSession)

    instance = janitor.CloudCostJanitor(
        region="us-east-1",
        profile=None,
        use_localstack=True,
        dry_run=True
    )

    assert instance.region == "us-east-1"
    assert instance.dry_run is True
    assert instance.report_data["execution_mode"] == "DRY_RUN"


def test_exemption_tag_logic(monkeypatch):
    """Verifies that the resource exemption detection logic functions as intended."""
    # Mock boto3 Session
    monkeypatch.setattr("boto3.Session", lambda *args, **kwargs: None)
    
    # We construct a dummy instance (passing None for session)
    # Since _initialize_aws_session is called in __init__, we patch it
    monkeypatch.setattr(janitor.CloudCostJanitor, "_initialize_aws_session", lambda s: None)
    
    instance = janitor.CloudCostJanitor(
        region="us-east-1",
        profile=None,
        use_localstack=True,
        dry_run=True
    )

    # Scenarios for resource tags
    no_tags = []
    normal_tags = [{"Key": "Name", "Value": "WebServer-Demo"}]
    exempt_tags_1 = [{"Key": "CostHygieneExempt", "Value": "True"}]
    exempt_tags_2 = [{"Key": "Production", "Value": "Always"}]

    assert instance.is_exempt(no_tags) is False
    assert instance.is_exempt(normal_tags) is False
    assert instance.is_exempt(exempt_tags_1) is True
    assert instance.is_exempt(exempt_tags_2) is True
