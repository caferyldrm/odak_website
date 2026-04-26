import psycopg2
import sys

host = 'aws-0-ap-southeast-1.pooler.supabase.com'
print(f'Trying {host} with longer timeout...')
try:
    conn = psycopg2.connect(
        host=host,
        port=6543,
        dbname='postgres',
        user='postgres.pmgbzwyumgbxsgehqsvc',
        password='05061964CafNa.',
        connect_timeout=15
    )
    print('\n[SUCCESS] Connected to Singapore!')
    conn.close()
except Exception as e:
    print(f'Error: {e}')
