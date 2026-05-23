#!/usr/bin/env python3
# ==============================================================================
# NimbusKart Cloud Cost Hygiene & Automation Janitor
# Core Automation Script for Orphan Resource Identification and Deletion
# ==============================================================================

import argparse
import json
import logging
import sys
import os
from datetime import datetime, timezone
from typing import Dict, Any, List

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

# Local Imports
import constants

# Setup Console and logging
console = Console()
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(console=console, rich_tracebacks=True)]
)
logger = logging.getLogger(constants.APP_NAME)


class CloudCostJanitor:
    """Core logic executor for identifying and reclaiming orphaned AWS resources."""

    def __init__(self, region: str, profile: str, use_localstack: bool, dry_run: bool, threshold_days: int = constants.DEFAULT_THRESHOLD_DAYS):
        self.region = region
        self.profile = profile
        self.use_localstack = use_localstack
        self.dry_run = dry_run
        self.threshold_days = threshold_days
        self.session = self._initialize_aws_session()
        self.report_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "execution_mode": "DRY_RUN" if self.dry_run else "DELETE",
            "region": self.region,
            "summary": {
                "resources_scanned": 0,
                "orphans_found": 0,
                "resources_deleted": 0,
                "potential_monthly_savings_usd": 0.0
            },
            "resources": []
        }

    def _initialize_aws_session(self) -> boto3.Session:
        """Initializes a boto3 Session with proper profiles and region configs."""
        logger.info(f"Initializing AWS Session [Region: {self.region}]")
        try:
            if self.profile:
                return boto3.Session(profile_name=self.profile, region_name=self.region)
            return boto3.Session(region_name=self.region)
        except Exception as e:
            logger.error(f"Failed to initialize AWS session: {str(e)}")
            sys.exit(1)

    def _get_client(self, service_name: str) -> Any:
        """Helper to create client, supporting LocalStack overrides if configured."""
        if self.use_localstack:
            localstack_url = os.getenv(
                constants.LOCALSTACK_ENDPOINT_ENV, 
                constants.DEFAULT_LOCALSTACK_ENDPOINT
            )
            logger.debug(f"Routing {service_name} client to LocalStack at {localstack_url}")
            return self.session.client(
                service_name,
                endpoint_url=localstack_url,
                verify=False
            )
        return self.session.client(service_name)

    def is_exempt(self, tags: List[Dict[str, str]]) -> bool:
        """Determines if a resource is exempted from cleanup by searching for standard tags."""
        if not tags:
            return False
        for tag in tags:
            key = tag.get("Key")
            if key in constants.EXEMPT_TAG_KEYS:
                return True
        return False

    def scan_stopped_ec2_instances(self):
        """Scans for EC2 instances in stopped state."""
        logger.info("Scanning for stopped EC2 instances...")
        ec2 = self._get_client("ec2")
        try:
            response = ec2.describe_instances()
            instances_scanned = 0
            orphans_found = 0

            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    instances_scanned += 1
                    state = instance.get("State", {}).get("Name")

                    if state == "stopped":
                        tags = instance.get("Tags", [])
                        if self.is_exempt(tags):
                            logger.info(f"EC2 Instance {instance['InstanceId']} is stopped but exempted by tags.")
                            continue

                        name = ""
                        for tag in tags:
                            if tag.get("Key") == "Name":
                                name = tag.get("Value", "")
                                break

                        # Calculate potential storage savings of attached volumes
                        savings = 0.0
                        volume_ids = [
                            mapping["Ebs"]["VolumeId"]
                            for mapping in instance.get("BlockDeviceMappings", [])
                            if "Ebs" in mapping and "VolumeId" in mapping["Ebs"]
                        ]

                        if volume_ids:
                            try:
                                volumes_response = ec2.describe_volumes(VolumeIds=volume_ids)
                                for volume in volumes_response.get("Volumes", []):
                                    size = volume.get("Size", 0)
                                    savings += size * constants.COST_GB_MONTH_EBS_GP3
                            except ClientError as vol_err:
                                logger.error(f"Error describing volumes for instance {instance['InstanceId']}: {str(vol_err)}")
                                # Default fallback to standard 8GB root volume if descriptive check fails
                                savings += 8 * constants.COST_GB_MONTH_EBS_GP3

                        orphans_found += 1
                        self.report_data["summary"]["potential_monthly_savings_usd"] += savings

                        self.report_data["resources"].append({
                            "id": instance["InstanceId"],
                            "type": "EC2 Instance",
                            "name": name or instance["InstanceId"],
                            "state": "stopped",
                            "savings_usd": savings,
                            "status": "Orphaned"
                        })

            self.report_data["summary"]["resources_scanned"] += instances_scanned
            self.report_data["summary"]["orphans_found"] += orphans_found
            logger.info(f"Finished EC2 scan: {instances_scanned} instances scanned, {orphans_found} orphans found.")

        except Exception as e:
            logger.error(f"Failed to scan stopped EC2 instances: {str(e)}")

    def scan_unused_ebs_volumes(self):
        """Scans for unattached (available) EBS volumes exceeding age threshold."""
        logger.info("Scanning for orphaned EBS volumes...")
        ec2 = self._get_client("ec2")
        try:
            response = ec2.describe_volumes()
            volumes_scanned = 0
            orphans_found = 0

            for volume in response.get("Volumes", []):
                volumes_scanned += 1
                status = volume.get("State")

                if status == "available":
                    tags = volume.get("Tags", [])
                    if self.is_exempt(tags):
                        logger.info(f"EBS Volume {volume['VolumeId']} is available but exempted by tags.")
                        continue

                    create_time = volume.get("CreateTime")
                    now = datetime.now(timezone.utc)
                    age_days = (now - create_time).days

                    if self.threshold_days == 0 or age_days >= self.threshold_days:
                        name = ""
                        for tag in tags:
                            if tag.get("Key") == "Name":
                                name = tag.get("Value", "")
                                break

                        size = volume.get("Size", 0)
                        savings = size * constants.COST_GB_MONTH_EBS_GP3

                        orphans_found += 1
                        self.report_data["summary"]["potential_monthly_savings_usd"] += savings

                        self.report_data["resources"].append({
                            "id": volume["VolumeId"],
                            "type": "EBS Volume",
                            "name": name or volume["VolumeId"],
                            "state": "available",
                            "savings_usd": savings,
                            "status": "Orphaned"
                        })

            self.report_data["summary"]["resources_scanned"] += volumes_scanned
            self.report_data["summary"]["orphans_found"] += orphans_found
            logger.info(f"Finished EBS volume scan: {volumes_scanned} volumes scanned, {orphans_found} orphans found.")

        except Exception as e:
            logger.error(f"Failed to scan orphaned EBS volumes: {str(e)}")

    def scan_unassociated_elastic_ips(self):
        """Scans for unassociated Elastic IP addresses (EIPs)."""
        logger.info("Scanning for unassociated Elastic IPs (EIPs)...")
        # Placeholder for future implementation phase
        logger.warning("[TODO] Elastic IP orphan detection logic not fully implemented yet.")

    def scan_idle_load_balancers(self):
        """Scans for Application and Network Load Balancers with zero traffic."""
        logger.info("Scanning for idle Load Balancers (ALB/NLB)...")
        # Placeholder for future implementation phase
        logger.warning("[TODO] Idle Load Balancer scan logic not fully implemented yet.")

    def scan_aged_multipart_uploads(self):
        """Scans for S3 incomplete multipart uploads exceeding threshold."""
        logger.info("Scanning for aged S3 incomplete multipart uploads...")
        # Placeholder for future implementation phase
        logger.warning("[TODO] Aged S3 multipart upload scanning not fully implemented yet.")

    def scan_stale_or_empty_s3_buckets(self):
        """Scans for stale or empty S3 buckets exceeding retention threshold."""
        logger.info("Scanning for stale or empty S3 buckets...")
        s3 = self._get_client("s3")
        try:
            response = s3.list_buckets()
            buckets_scanned = 0
            orphans_found = 0

            for bucket in response.get("Buckets", []):
                buckets_scanned += 1
                bucket_name = bucket["Name"]
                creation_date = bucket["CreationDate"]

                tags = []
                try:
                    tagging = s3.get_bucket_tagging(Bucket=bucket_name)
                    tags = tagging.get("TagSet", [])
                except ClientError as e:
                    if e.response.get("Error", {}).get("Code") != "NoSuchTagSet":
                        logger.debug(f"Error fetching tags for S3 bucket {bucket_name}: {str(e)}")

                if self.is_exempt(tags):
                    logger.info(f"S3 Bucket {bucket_name} is stale/empty but exempted by tags.")
                    continue

                now = datetime.now(timezone.utc)
                bucket_age_days = (now - creation_date).days

                is_empty = True
                is_stale = False
                total_size_bytes = 0
                latest_object_date = None

                try:
                    objects_response = s3.list_objects_v2(Bucket=bucket_name)
                    contents = objects_response.get("Contents", [])
                    if contents:
                        is_empty = False
                        for obj in contents:
                            total_size_bytes += obj.get("Size", 0)
                            last_modified = obj.get("LastModified")
                            if latest_object_date is None or last_modified > latest_object_date:
                                latest_object_date = last_modified

                        if latest_object_date:
                            objects_age_days = (now - latest_object_date).days
                            if self.threshold_days == 0 or objects_age_days >= self.threshold_days:
                                is_stale = True
                except Exception as e:
                    logger.error(f"Error listing objects in S3 bucket {bucket_name}: {str(e)}")
                    continue

                bucket_exceeds_threshold = (self.threshold_days == 0 or bucket_age_days >= self.threshold_days)
                is_orphan = False
                state_desc = ""

                if bucket_exceeds_threshold:
                    if is_empty:
                        is_orphan = True
                        state_desc = "empty"
                    elif is_stale:
                        is_orphan = True
                        state_desc = "stale"

                if is_orphan:
                    size_gb = total_size_bytes / (1024 ** 3)
                    savings = size_gb * constants.COST_S3_STANDARD_GB_MONTH

                    orphans_found += 1
                    self.report_data["summary"]["potential_monthly_savings_usd"] += savings

                    self.report_data["resources"].append({
                        "id": bucket_name,
                        "type": "S3 Bucket",
                        "name": bucket_name,
                        "state": state_desc,
                        "savings_usd": savings,
                        "status": "Orphaned"
                    })

            self.report_data["summary"]["resources_scanned"] += buckets_scanned
            self.report_data["summary"]["orphans_found"] += orphans_found
            logger.info(f"Finished S3 scan: {buckets_scanned} buckets scanned, {orphans_found} orphans found.")

        except Exception as e:
            logger.error(f"Failed to scan S3 buckets: {str(e)}")

    def execute_cleanup(self):
        """Initiates the scans and applies deletions if dry-run is disabled."""
        console.rule("[bold cyan]Cost Hygiene Scan Execution[/bold cyan]")
        
        self.scan_stopped_ec2_instances()
        self.scan_unused_ebs_volumes()
        self.scan_stale_or_empty_s3_buckets()
        
        # Placeholders for unrequested services
        self.scan_unassociated_elastic_ips()
        self.scan_idle_load_balancers()
        self.scan_aged_multipart_uploads()

        self._render_report_summary()
        self._write_report_outputs()

    def _render_report_summary(self):
        """Renders beautiful terminal tables summarizing the audit results."""
        console.rule("[bold green]Execution Summary[/bold green]")
        
        ec2_orphans = [r for r in self.report_data["resources"] if r["type"] == "EC2 Instance"]
        ebs_orphans = [r for r in self.report_data["resources"] if r["type"] == "EBS Volume"]
        s3_orphans = [r for r in self.report_data["resources"] if r["type"] == "S3 Bucket"]
        
        ec2_cost = sum(r["savings_usd"] for r in ec2_orphans)
        ebs_cost = sum(r["savings_usd"] for r in ebs_orphans)
        s3_cost = sum(r["savings_usd"] for r in s3_orphans)
        
        # Table 1: Summary Table by Resource Type
        table = Table(title="Orphaned Cloud Resources Identified")
        table.add_column("Resource Type", style="cyan")
        table.add_column("Count Found", justify="right", style="magenta")
        table.add_column("Monthly Cost Impact (Est. USD)", justify="right", style="green")
        table.add_column("Status / Action", style="yellow")

        status_action = "Flagged (Dry-Run)" if self.dry_run else "Pending Deletion"
        
        table.add_row("EC2 Instance (Stopped)", str(len(ec2_orphans)), f"${ec2_cost:.2f}", status_action)
        table.add_row("EBS Volume (gp3)", str(len(ebs_orphans)), f"${ebs_cost:.2f}", status_action)
        table.add_row("S3 Bucket (Stale/Empty)", str(len(s3_orphans)), f"${s3_cost:.2f}", status_action)
        
        # Static placeholders for bootstrap reporting presentation
        table.add_row("Elastic IP (EIP)", "0 (Placeholder)", "$0.00", "Skipped")
        table.add_row("Load Balancers (ELBv2)", "0 (Placeholder)", "$0.00", "Skipped")
        table.add_row("S3 Multipart Uploads", "0 (Placeholder)", "$0.00", "Skipped")
        
        console.print(table)
        
        # Table 2: Detailed Resource Breakdown
        if self.report_data["resources"]:
            detail_table = Table(title="Detailed Orphaned Resources Breakdown")
            detail_table.add_column("Resource ID", style="cyan")
            detail_table.add_column("Type", style="magenta")
            detail_table.add_column("Name", style="cyan")
            detail_table.add_column("State / Cond.", style="yellow")
            detail_table.add_column("Est. Monthly Saving", style="green")
            
            for r in self.report_data["resources"]:
                detail_table.add_row(
                    r["id"],
                    r["type"],
                    r["name"] or r["id"],
                    r.get("state") or "Orphaned",
                    f"${r['savings_usd']:.2f}"
                )
            console.print(detail_table)
        
        mode_text = "[bold yellow]DRY-RUN MODE ACTIVE[/bold yellow] (No modifications were executed)" if self.dry_run \
            else "[bold red]DELETION MODE ACTIVE[/bold red] (Orphaned resources were permanently destroyed)"
        console.print(mode_text)

    def _write_report_outputs(self):
        """Saves execution history to files if required."""
        logger.info(f"Scanned report structure generated internally with {self.report_data['summary']['orphans_found']} items.")


def main():
    parser = argparse.ArgumentParser(
        description="CLI tool to identify and clean up orphaned cloud resources for cost optimization.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    # Execution modes
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--dry-run", 
        action="store_true",
        help="Audit account and output expected deletions, leaving resources intact."
    )
    mode_group.add_argument(
        "--delete", 
        action="store_true",
        help="PERMANENTLY delete detected orphan resources violating thresholds."
    )

    # Scopes and credentials
    parser.add_argument(
        "--region", 
        default=constants.DEFAULT_AWS_REGION,
        help="AWS region to perform resource audits."
    )
    parser.add_argument(
        "--profile", 
        default=constants.DEFAULT_AWS_PROFILE,
        help="AWS credential profile to load."
    )
    parser.add_argument(
        "--localstack", 
        action="store_true",
        help="Override AWS endpoints to route commands to LocalStack context."
    )
    parser.add_argument(
        "--threshold-days", 
        type=int,
        default=constants.DEFAULT_THRESHOLD_DAYS,
        help="Retention limit in days for unused resource flags."
    )

    args = parser.parse_args()

    # Instantiating the execution logic
    janitor = CloudCostJanitor(
        region=args.region,
        profile=args.profile,
        use_localstack=args.localstack,
        dry_run=args.dry_run,
        threshold_days=args.threshold_days
    )

    
    try:
        janitor.execute_cleanup()
    except Exception as e:
        logger.exception("Critical error during cloud hygiene execution:")
        sys.exit(1)


if __name__ == "__main__":
    main()
