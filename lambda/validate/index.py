import json
import boto3
import os

client = boto3.client('cognito-idp')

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
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'OTP validated successfully',
                    'tokens': response['AuthenticationResult']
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
