#!/usr/bin/env python3
"""List and describe RDS instances in the configured AWS account/region."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")


def _client():
    region = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")
    kwargs = {}
    if region:
        kwargs["region_name"] = region
    return boto3.client("rds", **kwargs)


def _fmt_tags(tags: list[dict] | None) -> str:
    if not tags:
        return "-"
    return ", ".join(f"{t['Key']}={t['Value']}" for t in tags)


def describe_rds_instances() -> int:
    client = _client()
    paginator = client.get_paginator("describe_db_instances")

    instances: list[dict] = []
    for page in paginator.paginate():
        instances.extend(page.get("DBInstances", []))

    if not instances:
        print("No RDS instances found.")
        return 0

    region = client.meta.region_name or "(default)"
    print(f"Found {len(instances)} RDS instance(s) in {region}:\n")

    for db in sorted(instances, key=lambda d: d.get("DBInstanceIdentifier", "")):
        endpoint = db.get("Endpoint") or {}
        host = endpoint.get("Address", "-")
        port = endpoint.get("Port", "-")

        print(f"  {db['DBInstanceIdentifier']}")
        print(f"    Engine:        {db.get('Engine', '-')} {db.get('EngineVersion', '')}".rstrip())
        print(f"    Status:        {db.get('DBInstanceStatus', '-')}")
        print(f"    Class:         {db.get('DBInstanceClass', '-')}")
        print(f"    Storage:       {db.get('AllocatedStorage', '-')} GB ({db.get('StorageType', '-')})")
        print(f"    Multi-AZ:      {db.get('MultiAZ', False)}")
        print(f"    Endpoint:      {host}:{port}")
        print(f"    VPC:           {db.get('DBSubnetGroup', {}).get('VpcId', '-')}")
        print(f"    AZ:            {db.get('AvailabilityZone', '-')}")
        print(f"    Created:       {db.get('InstanceCreateTime', '-')}")
        print(f"    Tags:          {_fmt_tags(db.get('TagList'))}")
        print()

    return 0


def main() -> int:
    try:
        return describe_rds_instances()
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "Unknown")
        print(f"AWS error ({code}): {exc}", file=sys.stderr)
        return 1
    except BotoCoreError as exc:
        print(f"AWS SDK error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
