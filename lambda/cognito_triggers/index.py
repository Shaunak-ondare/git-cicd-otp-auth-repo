import os
import random
import boto3
import time
import re

dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')
ses = boto3.client('ses')

PHONE_PATTERN = re.compile(r"^\+[1-9]\d{7,14}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
OTP_VALIDITY_SECONDS = 300
OTP_VALIDITY_MINUTES = OTP_VALIDITY_SECONDS // 60

def handler(event, context):
    trigger_source = event.get('triggerSource')
    print(f"Trigger source: {trigger_source}")
    print(f"Event: {event}")
    
    if trigger_source == 'DefineAuthChallenge_Authentication':
        return define_auth_challenge(event)
        
    elif trigger_source == 'CreateAuthChallenge_Authentication':
        return create_auth_challenge(event)
        
    elif trigger_source == 'VerifyAuthChallengeResponse_Authentication':
        return verify_auth_challenge(event)
        
    return event

def define_auth_challenge(event):
    session = event['request']['session']
    
    if len(session) == 0:
        # First step: present custom challenge
        event['response']['issueTokens'] = False
        event['response']['failAuthentication'] = False
        event['response']['challengeName'] = 'CUSTOM_CHALLENGE'
    elif len(session) == 1 and session[0]['challengeName'] == 'CUSTOM_CHALLENGE' and session[0]['challengeResult']:
        # Second step: success
        event['response']['issueTokens'] = True
        event['response']['failAuthentication'] = False
    else:
        # Failed or wrong challenge
        event['response']['issueTokens'] = False
        event['response']['failAuthentication'] = True
        
    return event

def create_auth_challenge(event):
    if len(event['request']['session']) == 0:
        otp = str(random.randint(100000, 999999))
        user_id = event['userName']
        table_name = os.environ.get('TABLE_NAME')
        
        if table_name:
            table = dynamodb.Table(table_name)
            expires_at = int(time.time()) + OTP_VALIDITY_SECONDS
            otp_message = f'Your login OTP is: {otp}. This OTP is valid for {OTP_VALIDITY_MINUTES} minutes.'
            
            table.put_item(
                Item={
                    'user_id': user_id,
                    'otp': otp,
                    'expires_at': expires_at
                }
            )
            
            try:
                if PHONE_PATTERN.match(user_id):
                    sns.publish(
                        PhoneNumber=user_id,
                        Message=otp_message
                    )
                    print(f"OTP sent via SMS to {user_id}")
                elif EMAIL_PATTERN.match(user_id):
                    sender_email = os.environ.get('OTP_FROM_EMAIL')
                    if sender_email:
                        ses.send_email(
                            Source=sender_email,
                            Destination={'ToAddresses': [user_id]},
                            Message={
                                'Subject': {'Data': 'Your OTP'},
                                'Body': {
                                    'Text': {'Data': otp_message}
                                }
                            }
                        )
                        print(f"OTP sent via email to {user_id}")
                    else:
                        print(f"OTP_FROM_EMAIL is not configured. OTP for {user_id} is {otp}")
                else:
                    sns_topic = os.environ.get('SNS_TOPIC_ARN')
                    if sns_topic:
                        sns.publish(
                            TopicArn=sns_topic,
                            Message=otp_message,
                            Subject='Your OTP'
                        )
                        print(f"OTP published to SNS topic for {user_id}")
                    else:
                        print(f"No SMS destination configured. OTP for {user_id} is {otp}")
            except Exception as e:
                print(f"Failed to send OTP notification: {e}")
                
        # Send minimal payload back
        event['response']['publicChallengeParameters'] = {'message': 'OTP sent'}
        event['response']['privateChallengeParameters'] = {'otp': otp}
        
    return event

def verify_auth_challenge(event):
    user_id = event['userName']
    answer = event['request']['challengeAnswer']
    table_name = os.environ.get('TABLE_NAME')
    
    event['response']['answerCorrect'] = False
    
    if table_name:
        table = dynamodb.Table(table_name)
        response = table.get_item(Key={'user_id': user_id})
        item = response.get('Item')
        
        if item and item.get('otp') == answer:
            expires_at = item.get('expires_at', 0)
            if int(time.time()) <= expires_at:
                event['response']['answerCorrect'] = True
            
            # Delete item after use
            try:
                table.delete_item(Key={'user_id': user_id})
            except Exception as e:
                print(f"Error deleting OTP from DDB: {e}")
    else:
        # Fallback if DB not set
        if answer == event['request']['privateChallengeParameters'].get('otp'):
             event['response']['answerCorrect'] = True
             
    return event
