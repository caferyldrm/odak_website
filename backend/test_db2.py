import psycopg2
import sys

regions = [
    'us-east-1', 'us-east-2', 'us-west-1', 'us-west-2', 
    'ap-east-1', 'ap-southeast-1', 'ap-northeast-1', 'ap-northeast-2', 
    'ap-southeast-2', 'ap-south-1', 'eu-west-1', 'eu-west-2', 
    'eu-west-3', 'eu-central-1', 'ca-central-1', 'sa-east-1',
    'me-south-1', 'eu-south-1', 'af-south-1'
]
success = False

for region in regions:
    host = f'aws-0-{region}.pooler.supabase.com'
    print(f'Trying {host}...')
    try:
        conn = psycopg2.connect(
            host=host,
            port=6543,
            dbname='postgres',
            user='postgres.pmgbzwyumgbxsgehqsvc',
            password='05061964CafNa.',
            connect_timeout=2
        )
        print(f'\n[SUCCESS] The region is: {region} !!!')
        conn.close()
        success = True
        break
    except Exception as e:
        pass

if not success:
    print('Could not find region. Either password is wrong or pooler is disabled.')
