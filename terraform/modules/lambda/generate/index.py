import json
import random
import time
import boto3
import os

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')

TABLE_NAME = os.environ['TABLE_NAME']
table = dynamodb.Table(TABLE_NAME)

def handler(event, context):
    body = json.loads(event.get("body", "{}"))
    user_id = body.get("user_id")

    otp = str(random.randint(100000, 999999))
    expiry = int(time.time()) + 300

    table.put_item(
        Item={
            "user_id": user_id,
            "otp": otp,
            "expires_at": expiry
        }
    )

    sns.publish(
        PhoneNumber=user_id,
        Message=f"Your OTP is {otp}"
    )

    return {
        "statusCode": 200,
        "body": json.dumps({"message": "OTP sent"})
    }