import psycopg2
import sys

regions = ['eu-central-1', 'us-east-1', 'eu-west-1', 'eu-west-2', 'us-west-1', 'ap-south-1', 'ap-southeast-1']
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
            connect_timeout=3
        )
        print(f'SUCCESS! Region is: {region}')
        conn.close()
        success = True
        break
    except Exception as e:
        pass

if not success:
    print('Could not find region.')
