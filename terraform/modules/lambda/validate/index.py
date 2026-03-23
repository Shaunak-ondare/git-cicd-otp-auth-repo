import json
import time
import boto3
import os

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ['TABLE_NAME']
table = dynamodb.Table(TABLE_NAME)

def handler(event, context):
    body = json.loads(event.get("body", "{}"))
    user_id = body.get("user_id")
    otp_input = body.get("otp")

    res = table.get_item(Key={"user_id": user_id})
    item = res.get("Item")

    if not item:
        return {"statusCode": 400, "body": "OTP not found"}

    if int(time.time()) > item["expires_at"]:
        return {"statusCode": 400, "body": "OTP expired"}

    if otp_input != item["otp"]:
        return {"statusCode": 400, "body": "Invalid OTP"}

    table.delete_item(Key={"user_id": user_id})

    return {"statusCode": 200, "body": "OTP verified"}