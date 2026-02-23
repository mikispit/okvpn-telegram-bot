import os
import re
import requests

IRON_SESSION = os.getenv("IRON_SESSION", "YOUR_IRON_SESSION_COOKIE_HERE")
SUBSCRIPTION_ID = os.geteven("SUBSCRIPTION_ID", "YOUR_SUBSCRIPTION_ID_HERE")

def get_access_token():
    resp = requests.get(
        "https://lk.okvpn.io",
        headers={
            "Cookie": f"iron-session={IRON_SESSION}",
            "RSC": "1",
        }
    )
    match = re.search(r'"accessToken":"([^"]+)"', resp.text)
    if not match:
        raise Exception("Не удалось получить accessToken")
    return match.group(1)

def generate_key(protocol="vless", country="fastest"):
    token = get_access_token()
    resp = requests.post(
        "https://api.okvpn.io/key/v2",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "X-Origin": "lk",
            "X-Project-Id": "okvpn",
        },
        json={
            "country": country,
            "protocol": protocol,
            "subscriptionId": SUBSCRIPTION_ID,
        }
    )
    return resp.json()

if __name__ == "__main__":
    result = generate_key("vless", "fastest")
    print(result)
    
    