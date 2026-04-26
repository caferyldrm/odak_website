import urllib.request

url = "https://pmgbzwyumgbxsgehqsvc.supabase.co"
req = urllib.request.Request(url, method="HEAD")
try:
    with urllib.request.urlopen(req) as response:
        print("Headers:")
        for k, v in response.headers.items():
            print(f"{k}: {v}")
except Exception as e:
    print(f"Error: {e}")
