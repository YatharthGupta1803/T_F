"""
Traffic Context Service — MapMyIndia Integration
Bengaluru Traffic Police — EventWise

Provides real-time traffic intelligence from MapMyIndia APIs.
Graceful degradation: returns None with logged warning if credentials
are missing or API is unreachable.
"""
import os
import time
import requests


class TrafficContextService:
    """Real-time traffic intelligence from MapMyIndia."""

    BASE_URL = "https://apis.mappls.com/advancedmaps/v1"
    TOKEN_URL = "https://outpost.mappls.com/api/security/oauth/token"

    def __init__(self):
        self.access_token = os.environ.get("MMI_ACCESS_TOKEN", "")
        self.api_key = os.environ.get("MMI_API_KEY", "")
        self.client_id = os.environ.get("MMI_CLIENT_ID", "")
        self.client_secret = os.environ.get("MMI_CLIENT_SECRET", "")
        self._bearer_token = None
        self._token_expiry = 0
        self._available = False

        if self.access_token or self.api_key or (self.client_id and self.client_secret):
            self._available = True
            print("✅ MapMyIndia traffic context service configured.")
        else:
            print("⚠️  MapMyIndia credentials not configured. Traffic context will use fallback.")
            print("   Set MMI_ACCESS_TOKEN or MMI_CLIENT_ID + MMI_CLIENT_SECRET env vars.")

    @property
    def is_available(self):
        return self._available

    def _get_token(self) -> str:
        """Get OAuth2 bearer token, refreshing if needed."""
        # If we have a direct access token, use it
        if self.access_token:
            return self.access_token

        # Check if current token is still valid
        if self._bearer_token and time.time() < self._token_expiry:
            return self._bearer_token

        # Refresh token via OAuth2
        if self.client_id and self.client_secret:
            try:
                resp = requests.post(
                    self.TOKEN_URL,
                    data={
                        "grant_type": "client_credentials",
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                    },
                    timeout=10,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    self._bearer_token = data.get("access_token", "")
                    self._token_expiry = time.time() + data.get("expires_in", 3600) - 60
                    return self._bearer_token
            except Exception as e:
                print(f"⚠️  MapMyIndia token refresh failed: {e}")

        return self.access_token or ""

    def get_traffic_context(self, lat: float, lon: float, radius_km: float = 2.0) -> dict:
        """
        Get traffic context for a location.
        """
        if not self._available:
            return None

        token = self._get_token()
        
        # Decide authentication mode:
        # If we have OAuth credentials / token, use Bearer header and standard URL path: BASE_URL/traffic_status
        # If we only have MMI_API_KEY, use the key in URL path: BASE_URL/<API_KEY>/traffic_status
        if token and (self.client_id and self.client_secret or self.access_token):
            url = "https://apis.mappls.com/advancedmaps/v1/traffic_status"
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }
        elif self.api_key:
            url = f"https://apis.mappls.com/advancedmaps/v1/{self.api_key}/traffic_status"
            headers = {
                "Accept": "application/json",
            }
        else:
            url = "https://apis.mappls.com/advancedmaps/v1/traffic_status"
            headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }

        params = {
            "lat": lat,
            "lng": lon,
            "radius": int(radius_km * 1000),  # meters
        }

        print("\n" + "═" * 50)
        print("🚦 MAPMYINDIA REQUEST DEBUG:")
        print(f"  URL: {url}")
        print(f"  Headers: {headers}")
        print(f"  Params: {params}")
        print(f"  Token (first 10): {token[:10] if token else 'None'}")
        print(f"  API Key: {self.api_key[:10] if self.api_key else 'None'}")

        try:
            resp = requests.get(url, params=params, headers=headers, timeout=10)
            
            print("🚦 MAPMYINDIA RESPONSE:")
            print(f"  Status Code: {resp.status_code}")
            print(f"  Response Headers: {dict(resp.headers)}")
            print(f"  Response Body: {resp.text}")
            print("═" * 50 + "\n")

            if resp.status_code == 200:
                data = resp.json()
                return self._parse_traffic_response(data)
            else:
                print(f"⚠️  MapMyIndia API returned {resp.status_code} — using estimated context")
                return self._get_estimated_context(lat, lon)

        except requests.exceptions.Timeout:
            print("⚠️  MapMyIndia API timeout — using estimated context")
            print("═" * 50 + "\n")
            return self._get_estimated_context(lat, lon)
        except Exception as e:
            print(f"⚠️  MapMyIndia API error: {e}")
            print("═" * 50 + "\n")
            return self._get_estimated_context(lat, lon)

    def _parse_traffic_response(self, data: dict) -> dict:
        """Parse MapMyIndia traffic response into standardised format."""
        # Extract from MapMyIndia response format
        results = data.get("results", data)
        if isinstance(results, list) and results:
            results = results[0]

        congestion = results.get("congestion", results.get("traffic_index", 50))
        speed = results.get("speed", results.get("average_speed", 25))
        incidents = results.get("incidents", results.get("incident_count", 0))

        # Normalise congestion index to 0-100
        if isinstance(congestion, str):
            congestion_map = {"free": 10, "moderate": 40, "heavy": 70, "severe": 90}
            congestion = congestion_map.get(congestion.lower(), 50)

        congestion = min(max(int(congestion), 0), 100)

        # Density label
        if congestion >= 75:
            density = "Heavy"
            health = "Congested"
        elif congestion >= 50:
            density = "Moderate"
            health = "Slow Moving"
        elif congestion >= 25:
            density = "Light"
            health = "Normal Flow"
        else:
            density = "Free Flow"
            health = "Clear"

        return {
            "congestion_index": congestion,
            "traffic_density": density,
            "average_speed": round(float(speed), 1),
            "nearby_incidents": int(incidents) if incidents else 0,
            "route_health": health,
            "live_data": True,
            "source": "MapMyIndia Traffic API",
        }

    def _get_estimated_context(self, lat: float, lon: float) -> dict:
        """
        Estimated context when API fails but credentials exist.
        Uses time-of-day heuristics for Bengaluru.
        NOT fake data — clearly labeled as estimated.
        """
        from datetime import datetime
        now = datetime.now()
        hour = now.hour

        # Bengaluru traffic patterns (well-documented)
        if hour in {8, 9, 18, 19}:
            congestion, density, speed = 72, "Heavy", 15
        elif hour in {7, 10, 17, 20}:
            congestion, density, speed = 55, "Moderate", 22
        elif 0 <= hour <= 5:
            congestion, density, speed = 12, "Free Flow", 45
        else:
            congestion, density, speed = 38, "Light", 30

        health = "Congested" if congestion >= 70 else "Normal Flow"

        return {
            "congestion_index": congestion,
            "traffic_density": density,
            "average_speed": speed,
            "nearby_incidents": 0,
            "route_health": health,
            "live_data": False,
            "source": "Estimated (MapMyIndia API fallback)",
        }

    def get_route_conditions(self, origin_lat, origin_lon, dest_lat, dest_lon) -> dict:
        """Get route-level traffic conditions between two points."""
        if not self._available:
            return None

        token = self._get_token()
        if not token:
            return None

        try:
            url = f"{self.BASE_URL}/{token}/route_traffic"
            params = {
                "start": f"{origin_lat},{origin_lon}",
                "end": f"{dest_lat},{dest_lon}",
            }
            headers = {"Authorization": f"Bearer {token}"}
            resp = requests.get(url, params=params, headers=headers, timeout=10)

            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            print(f"⚠️  Route conditions API error: {e}")

        return None
