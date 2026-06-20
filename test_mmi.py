"""
Standalone MapMyIndia (Mappls) API Verification Script
Bengaluru Traffic Police — EventWise
"""
import os
import requests
import json

# Load credentials from environment
CLIENT_ID = os.environ.get("MMI_CLIENT_ID", "96dHZVzsAusZ8nA7U7ip-3jjiAKmVEeWZLXL6iejrXibkArxOyTaXgTvCueHzbPOt0zbmIiqJ6QkygtTKgcBMw==")
CLIENT_SECRET = os.environ.get("MMI_CLIENT_SECRET", "lrFxI-iSEg_QB1D4aq9QgGJTlNYDpXy8hfBF182mx7OHAoMnZGLvWV5vJ4V_dbUFckODFlluAx5VphauUzMdI4caqVaLMbp9")
API_KEY = os.environ.get("MMI_API_KEY", "add5fc080e38220f8949b3cfb82728c5")

TOKEN_URL = "https://outpost.mappls.com/api/security/oauth/token"

def test_all():
    print("=" * 60)
    print("🚦 Starting MapMyIndia (Mappls) API Diagnostics...")
    print("=" * 60)
    print(f"Client ID:      {CLIENT_ID[:15]}...")
    print(f"Client Secret:  {CLIENT_SECRET[:15]}...")
    print(f"API Key:        {API_KEY[:10]}...")
    print("-" * 60)

    # 1. Generate Token
    token = None
    try:
        resp = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
            },
            timeout=10
        )
        print(f"1. OAuth Token Generation:")
        print(f"   Status Code: {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            token = data.get("access_token")
            print(f"   ✅ Token generated: {token[:12]}...")
        else:
            print(f"   ❌ Failed to generate token: {resp.text}")
    except Exception as e:
        print(f"   ❌ Exception generating token: {e}")

    print("-" * 60)

    # 2. Test Geocoding API (Standard Map/Search API)
    if token:
        try:
            url = f"https://atlas.mappls.com/api/places/geocode"
            resp = requests.get(
                url,
                params={"address": "Kempfort Mall Bengaluru", "access_token": token},
                timeout=10
            )
            print(f"2. Geocoding API (atlas.mappls.com):")
            print(f"   Status Code: {resp.status_code}")
            if resp.status_code == 200:
                print(f"   ✅ Success! MapMyIndia Core Maps/Search is active.")
                res = resp.json().get("copResults", {})
                print(f"      Matched address: {res.get('formattedAddress')}")
            else:
                print(f"   ❌ Failed: {resp.text}")
        except Exception as e:
            print(f"   ❌ Exception in Geocoding: {e}")
    else:
        print("2. Geocoding API: Skipped (no token)")

    print("-" * 60)

    # 3. Test Routing API (v2 Route)
    if token:
        try:
            url = "https://apis.mappls.com/advancedmaps/v2/route"
            resp = requests.get(
                url,
                params={"locations": "13.003,77.589;13.050,77.593", "profile": "driving"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10
            )
            print(f"3. Routing API v2 (apis.mappls.com):")
            print(f"   Status Code: {resp.status_code}")
            if resp.status_code == 200:
                print(f"   ✅ Success! Routing is active.")
            elif resp.status_code == 401:
                print(f"   ⚠️  Access Denied (401): {resp.json().get('msg')}")
                print(f"      👉 Action Required: Enable 'Routing API' on your Mappls console.")
            else:
                print(f"   ❌ Failed: {resp.text}")
        except Exception as e:
            print(f"   ❌ Exception in Routing: {e}")
    else:
        print("3. Routing API: Skipped (no token)")

    print("-" * 60)

    # 4. Test Traffic Status API (advancedmaps/v1)
    try:
        url = f"https://apis.mappls.com/advancedmaps/v1/{API_KEY}/traffic_status"
        resp = requests.get(
            url,
            params={"lat": 13.003, "lng": 77.589, "radius": 2000},
            timeout=10
        )
        print(f"4. Traffic Status API (v1 Key):")
        print(f"   Status Code: {resp.status_code}")
        if resp.status_code == 200:
            print(f"   ✅ Success! Traffic API is active.")
        elif resp.status_code == 412:
            print(f"   ⚠️  Precondition Failed (412).")
            print(f"      👉 Action Required: Enable 'Traffic API' / 'Maps SDK' on Mappls console.")
        else:
            print(f"   ❌ Failed: {resp.text}")
    except Exception as e:
        print(f"   ❌ Exception in Traffic: {e}")

    print("=" * 60)
    print("📋 Diagnostic Run Completed.")
    print("=" * 60)

if __name__ == "__main__":
    test_all()
