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


def test_scan_stopped_ec2_instances(monkeypatch):
    """Verifies that stopped EC2 instances are correctly scanned and added."""
    from datetime import datetime, timezone

    class MockEC2Client:
        def describe_instances(self):
            return {
                "Reservations": [
                    {
                        "Instances": [
                            {
                                "InstanceId": "i-1234567890abcdef0",
                                "State": {"Name": "stopped"},
                                "Tags": [{"Key": "Name", "Value": "test-stopped-instance"}],
                                "BlockDeviceMappings": [
                                    {
                                        "DeviceName": "/dev/sda1",
                                        "Ebs": {"VolumeId": "vol-12345"}
                                    }
                                ]
                            },
                            {
                                "InstanceId": "i-0987654321fedcba0",
                                "State": {"Name": "running"},
                                "Tags": [{"Key": "Name", "Value": "test-running-instance"}],
                                "BlockDeviceMappings": []
                            }
                        ]
                    }
                ]
            }
            
        def describe_volumes(self, VolumeIds=None):
            return {
                "Volumes": [
                    {
                        "VolumeId": "vol-12345",
                        "Size": 10,
                        "State": "in-use"
                    }
                ]
            }

    monkeypatch.setattr("boto3.Session", lambda *args, **kwargs: None)
    monkeypatch.setattr(janitor.CloudCostJanitor, "_initialize_aws_session", lambda s: None)
    
    instance = janitor.CloudCostJanitor(
        region="us-east-1",
        profile=None,
        use_localstack=True,
        dry_run=True
    )
    
    monkeypatch.setattr(instance, "_get_client", lambda service: MockEC2Client())
    
    instance.scan_stopped_ec2_instances()
    
    # Assert that only the stopped instance was caught
    assert len(instance.report_data["resources"]) == 1
    resource = instance.report_data["resources"][0]
    assert resource["id"] == "i-1234567890abcdef0"
    assert resource["type"] == "EC2 Instance"
    assert resource["state"] == "stopped"
    # Size 10 GB * 0.08 USD/GB/Month = 0.80 USD
    assert abs(resource["savings_usd"] - 0.80) < 0.01
    assert instance.report_data["summary"]["orphans_found"] == 1
    assert instance.report_data["summary"]["resources_scanned"] == 2


def test_scan_unused_ebs_volumes(monkeypatch):
    """Verifies that unattached EBS volumes are correctly identified."""
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    
    class MockEC2Client:
        def describe_volumes(self):
            return {
                "Volumes": [
                    {
                        "VolumeId": "vol-available",
                        "State": "available",
                        "Size": 20,
                        "CreateTime": now - timedelta(days=10),
                        "Tags": [{"Key": "Name", "Value": "orphaned-volume"}]
                    },
                    {
                        "VolumeId": "vol-new-available",
                        "State": "available",
                        "Size": 15,
                        "CreateTime": now - timedelta(hours=2),
                        "Tags": [{"Key": "Name", "Value": "newly-created-volume"}]
                    },
                    {
                        "VolumeId": "vol-inuse",
                        "State": "in-use",
                        "Size": 30,
                        "CreateTime": now - timedelta(days=10),
                        "Tags": []
                    }
                ]
            }

    monkeypatch.setattr("boto3.Session", lambda *args, **kwargs: None)
    monkeypatch.setattr(janitor.CloudCostJanitor, "_initialize_aws_session", lambda s: None)
    
    instance = janitor.CloudCostJanitor(
        region="us-east-1",
        profile=None,
        use_localstack=True,
        dry_run=True,
        threshold_days=7
    )
    
    monkeypatch.setattr(instance, "_get_client", lambda service: MockEC2Client())
    
    instance.scan_unused_ebs_volumes()
    
    # With threshold 7, only vol-available (10 days old) should be captured
    assert len(instance.report_data["resources"]) == 1
    resource = instance.report_data["resources"][0]
    assert resource["id"] == "vol-available"
    assert resource["savings_usd"] == 20 * 0.08
    assert instance.report_data["summary"]["orphans_found"] == 1
    assert instance.report_data["summary"]["resources_scanned"] == 3


def test_scan_stale_or_empty_s3_buckets(monkeypatch):
    """Verifies that empty and stale S3 buckets are scanned correctly."""
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    
    class MockS3Client:
        def list_buckets(self):
            return {
                "Buckets": [
                    {
                        "Name": "empty-bucket-old",
                        "CreationDate": now - timedelta(days=15)
                    },
                    {
                        "Name": "stale-bucket-old",
                        "CreationDate": now - timedelta(days=15)
                    },
                    {
                        "Name": "active-bucket",
                        "CreationDate": now - timedelta(days=15)
                    },
                    {
                        "Name": "empty-bucket-new",
                        "CreationDate": now - timedelta(days=2)
                    }
                ]
            }
            
        def get_bucket_tagging(self, Bucket):
            from botocore.exceptions import ClientError
            error_response = {"Error": {"Code": "NoSuchTagSet", "Message": "The TagSet does not exist"}}
            raise ClientError(error_response, "GetBucketTagging")
            
        def list_objects_v2(self, Bucket):
            if Bucket == "empty-bucket-old" or Bucket == "empty-bucket-new":
                return {"Contents": [], "KeyCount": 0}
            elif Bucket == "stale-bucket-old":
                return {
                    "Contents": [
                        {
                            "Key": "old-file.txt",
                            "Size": 1024 * 1024 * 1024, # 1 GB
                            "LastModified": now - timedelta(days=10)
                        }
                    ]
                }
            elif Bucket == "active-bucket":
                return {
                    "Contents": [
                        {
                            "Key": "new-file.txt",
                            "Size": 500,
                            "LastModified": now - timedelta(days=1)
                        }
                    ]
                }
            return {}

    monkeypatch.setattr("boto3.Session", lambda *args, **kwargs: None)
    monkeypatch.setattr(janitor.CloudCostJanitor, "_initialize_aws_session", lambda s: None)
    
    instance = janitor.CloudCostJanitor(
        region="us-east-1",
        profile=None,
        use_localstack=True,
        dry_run=True,
        threshold_days=7
    )
    
    monkeypatch.setattr(instance, "_get_client", lambda service: MockS3Client())
    
    instance.scan_stale_or_empty_s3_buckets()
    
    assert len(instance.report_data["resources"]) == 2
    
    ids = [r["id"] for r in instance.report_data["resources"]]
    assert "empty-bucket-old" in ids
    assert "stale-bucket-old" in ids
    assert "active-bucket" not in ids
    assert "empty-bucket-new" not in ids
    
    stale_bucket_res = [r for r in instance.report_data["resources"] if r["id"] == "stale-bucket-old"][0]
    assert stale_bucket_res["state"] == "stale"
    assert abs(stale_bucket_res["savings_usd"] - 0.023) < 0.001

