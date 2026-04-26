import psycopg2
import sys

regions = [
    'eu-central-1', 'eu-west-2', 'us-east-1', 'eu-west-1', 'eu-west-3', 
    'us-east-2', 'us-west-1', 'us-west-2', 'ap-southeast-1', 'ap-south-1'
]

for region in regions:
    host = f'aws-0-{region}.pooler.supabase.com'
    try:
        conn = psycopg2.connect(
            host=host,
            port=6543,
            dbname='postgres',
            user='postgres.pmgbzwyumgbxsgehqsvc',
            password='05061964CafNa.',
            connect_timeout=3
        )
        print(f'[SUCCESS] Connected to {region}!')
        conn.close()
        break
    except Exception as e:
        err = str(e).strip()
        if 'Tenant or user not found' in err:
            pass # Wrong region
        elif 'password authentication failed' in err:
            print(f'[FOUND REGION] {region} - but WRONG PASSWORD!')
        else:
            print(f'{region}: {err}')
