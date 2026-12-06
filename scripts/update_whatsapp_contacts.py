#!/usr/bin/env python3
"""Safely persist the existing driver and maintenance WhatsApp contacts in DynamoDB."""

import argparse
import getpass
import json
import re
import sys


TABLE_DEFAULT = "UreaBack-TableCD117FA1-79FIIUM5CUAM"
POOL_DEFAULT = "us-east-1_XQu058WzA"
COMPANY_DEFAULT = "white-martins"
ACCOUNT_DEFAULT = "836747816935"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--company", default=COMPANY_DEFAULT)
    parser.add_argument("--table", default=TABLE_DEFAULT)
    parser.add_argument("--user-pool", default=POOL_DEFAULT)
    parser.add_argument("--expected-account", default=ACCOUNT_DEFAULT)
    return parser.parse_args()


def valid_phone(value):
    return bool(re.fullmatch(r"[0-9]{8,15}", value))


def lookup_user(cognito, pool_id, attribute, value):
    response = cognito.list_users(
        UserPoolId=pool_id,
        Filter=f'{attribute} = "{value}"',
        Limit=2,
    )
    users = response.get("Users", [])
    if len(users) != 1:
        raise RuntimeError(f"Expected exactly one Cognito user for {attribute}; found {len(users)}")
    return {item["Name"]: item.get("Value", "") for item in users[0].get("Attributes", [])}


def make_item(pk, sk, version, profile):
    return {
        "pk": {"S": pk},
        "sk": {"S": sk},
        "v": {"N": str(version)},
        "d": {"S": json.dumps(profile, ensure_ascii=False, separators=(",", ":"))},
    }


def transaction_for_profile(table, company, profile):
    key = {"pk": {"S": f"C#{company}"}, "sk": {"S": f"F#U#{profile['id']}"}}
    current = table.get_item(Key={k: v["S"] for k, v in key.items()}, ConsistentRead=True).get("Item")
    body = json.dumps(profile, ensure_ascii=False, separators=(",", ":"))
    if current is None:
        return {
            "Put": {
                "TableName": table.name,
                "Item": make_item(f"C#{company}", f"F#U#{profile['id']}", 1, profile),
                "ConditionExpression": "attribute_not_exists(#pk)",
                "ExpressionAttributeNames": {"#pk": "pk"},
            }
        }
    old_profile = json.loads(current["d"])
    if old_profile.get("id") != profile["id"] or old_profile.get("email", "").lower() != profile["email"].lower():
        raise RuntimeError("A different user profile already occupies the Cognito subject key")
    if old_profile.get("role") != profile["role"]:
        raise RuntimeError("The stored profile role does not match Cognito")
    version = int(current["v"])
    return {
        "Update": {
            "TableName": table.name,
            "Key": key,
            "UpdateExpression": "SET #d = :d, #v = :new",
            "ConditionExpression": "#v = :old",
            "ExpressionAttributeNames": {"#d": "d", "#v": "v"},
            "ExpressionAttributeValues": {
                ":d": {"S": body},
                ":new": {"N": str(version + 1)},
                ":old": {"N": str(version)},
            },
        }
    }


def main():
    import boto3

    args = parse_args()
    session = boto3.Session(region_name="us-east-1")
    identity = session.client("sts").get_caller_identity()
    account = identity["Account"]
    if account != args.expected_account:
        raise RuntimeError(f"Wrong AWS account: expected {args.expected_account}, got {account}")
    if identity["Arn"].endswith(":root"):
        raise RuntimeError("Refusing to write as the AWS root user; switch CloudShell to a scoped IAM role")

    cognito = session.client("cognito-idp")
    ddb = session.resource("dynamodb")
    table = ddb.Table(args.table)

    driver_sub = getpass.getpass("Driver Cognito sub: ")
    maintenance_email = getpass.getpass("Maintenance account email: ")
    driver_user = lookup_user(cognito, args.user_pool, "sub", driver_sub)
    maintenance_user = lookup_user(cognito, args.user_pool, "email", maintenance_email)
    for attributes, expected_role in ((driver_user, "driver"), (maintenance_user, "maintenance")):
        if attributes.get("custom:companyId") != args.company or attributes.get("custom:role") != expected_role:
            raise RuntimeError("Cognito role/company does not match the requested contact")

    driver_key = {"pk": f"C#{args.company}", "sk": f"F#D#{driver_sub}"}
    stored_driver = table.get_item(Key=driver_key, ConsistentRead=True).get("Item")
    if stored_driver is None:
        raise RuntimeError("The driver's fleet record was not found; no writes were made")
    driver = json.loads(stored_driver["d"])
    if driver.get("id") != driver_sub:
        raise RuntimeError("Driver record identity mismatch; no writes were made")

    driver_phone = getpass.getpass("Driver WhatsApp phone (country code, digits only): ")
    maintenance_phone = getpass.getpass("Maintenance WhatsApp phone (country code, digits only): ")
    if not valid_phone(driver_phone) or not valid_phone(maintenance_phone):
        raise RuntimeError("Phone numbers must contain 8 to 15 digits and no plus sign")
    if getpass.getpass("Type APPLY to write both contacts to DynamoDB: ") != "APPLY":
        print("Cancelled; no records changed.")
        return

    driver["phone"] = driver_phone
    driver_version = int(stored_driver["v"])
    driver_update = {
        "Update": {
            "TableName": table.name,
            "Key": {k: {"S": v} for k, v in driver_key.items()},
            "UpdateExpression": "SET #d = :d, #v = :new",
            "ConditionExpression": "#v = :old",
            "ExpressionAttributeNames": {"#d": "d", "#v": "v"},
            "ExpressionAttributeValues": {
                ":d": {"S": json.dumps(driver, ensure_ascii=False, separators=(",", ":"))},
                ":new": {"N": str(driver_version + 1)},
                ":old": {"N": str(driver_version)},
            },
        }
    }

    def profile(attributes, role, phone, fallback_name):
        email = attributes.get("email", "")
        if not email:
            raise RuntimeError(f"Cognito {role} account has no verified email")
        return {
            "id": attributes["sub"],
            "name": attributes.get("name") or fallback_name,
            "email": email,
            "role": role,
            "phone": phone,
        }

    driver_profile = profile(driver_user, "driver", driver_phone, driver.get("name", "Driver"))
    maintenance_profile = profile(
        maintenance_user, "maintenance", maintenance_phone, maintenance_user.get("email", "Maintenance")
    )
    client = session.client("dynamodb")
    client.transact_write_items(
        TransactItems=[
            driver_update,
            transaction_for_profile(table, args.company, driver_profile),
            transaction_for_profile(table, args.company, maintenance_profile),
        ]
    )

    for key, expected in (
        (driver_key, driver_phone),
        ({"pk": f"C#{args.company}", "sk": f"F#U#{driver_profile['id']}"}, driver_phone),
        ({"pk": f"C#{args.company}", "sk": f"F#U#{maintenance_profile['id']}"}, maintenance_phone),
    ):
        item = table.get_item(Key=key, ConsistentRead=True).get("Item")
        if item is None or json.loads(item["d"]).get("phone") != expected:
            raise RuntimeError("Post-write verification failed")
    print("Verified: driver fleet phone and both user profiles saved in DynamoDB.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Contact update failed: {error}", file=sys.stderr)
        sys.exit(1)
