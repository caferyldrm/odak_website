import urllib.request
import json

url = "http://ip-api.com/json/2406:da18:243:7429:ca5f:594e:6cbe:83f8"
try:
    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())
        print(f"City: {data.get('city')}, Country: {data.get('country')}")
except Exception as e:
    print(f"Error: {e}")
