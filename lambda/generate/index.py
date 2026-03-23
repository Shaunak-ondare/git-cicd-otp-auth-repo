import json
import boto3
import os

client = boto3.client('cognito-idp')

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        phone_number = body.get('phone_number') or body.get('email') or body.get('username')
        
        if not phone_number:
            return {'statusCode': 400, 'body': json.dumps({'error': 'phone_number/email/username is required'})}
            
        user_pool_id = os.environ['USER_POOL_ID']
        client_id = os.environ['USER_POOL_CLIENT_ID']
        
        try:
            # Initiate Custom Auth Flow
            response = client.admin_initiate_auth(
                UserPoolId=user_pool_id,
                ClientId=client_id,
                AuthFlow='CUSTOM_AUTH',
                AuthParameters={
                    'USERNAME': phone_number
                }
            )
        except client.exceptions.UserNotFoundException:
            # Auto-create user if they don't exist
            client.admin_create_user(
                UserPoolId=user_pool_id,
                Username=phone_number,
                MessageAction='SUPPRESS' # don't send welcome email
            )
            # Try again
            response = client.admin_initiate_auth(
                UserPoolId=user_pool_id,
                ClientId=client_id,
                AuthFlow='CUSTOM_AUTH',
                AuthParameters={
                    'USERNAME': phone_number
                }
            )
            
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'OTP generated and sent successfully',
                'session': response.get('Session'),
                'username': phone_number
            })
        }
    except Exception as e:
        print(f"Error generating OTP: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}
