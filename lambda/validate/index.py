import json
import boto3
import os
import re

client = boto3.client('cognito-idp')
ses = boto3.client('ses')
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        username = body.get('username') or body.get('phone_number') or body.get('email')
        otp = body.get('otp')
        session = body.get('session')
        
        if not all([username, otp, session]):
            return {'statusCode': 400, 'body': json.dumps({'error': 'username, otp, and session are required'})}
            
        client_id = os.environ['USER_POOL_CLIENT_ID']
        
        try:
            response = client.admin_respond_to_auth_challenge(
                UserPoolId=os.environ['USER_POOL_ID'],
                ClientId=client_id,
                ChallengeName='CUSTOM_CHALLENGE',
                Session=session,
                ChallengeResponses={
                    'USERNAME': username,
                    'ANSWER': otp
                }
            )
        except client.exceptions.NotAuthorizedException:
             return {'statusCode': 401, 'body': json.dumps({'error': 'Invalid OTP or Session expired.'})}
             
        if 'AuthenticationResult' in response:
            auth_result = response['AuthenticationResult']
            token_validity_seconds = auth_result.get('ExpiresIn')

            if EMAIL_PATTERN.match(username):
                sender_email = os.environ.get('OTP_FROM_EMAIL')
                if sender_email and token_validity_seconds:
                    validity_minutes = max(1, token_validity_seconds // 60)
                    try:
                        ses.send_email(
                            Source=sender_email,
                            Destination={'ToAddresses': [username]},
                            Message={
                                'Subject': {'Data': 'OTP validation successful'},
                                'Body': {
                                    'Text': {
                                        'Data': (
                                            'Your OTP validation is successful and access has been granted. '
                                            f'Your access token is valid for approximately {validity_minutes} minutes.'
                                        )
                                    }
                                }
                            }
                        )
                    except Exception as email_error:
                        print(f"Failed to send validation success email: {email_error}")

            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'OTP validated successfully',
                    'tokens': auth_result
                })
            }
        else:
            return {
                'statusCode': 401,
                'body': json.dumps({'error': 'Invalid OTP'})
            }
            
    except Exception as e:
        print(f"Error validating OTP: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}
