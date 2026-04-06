"""
Meural API client — cloud + local interfaces.
Auth: AWS Cognito (boto3) → JWT token → API requests with Authorization: Token <jwt>
"""
import os
import requests
import boto3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

CLOUD_BASE = "https://api.meural.com/v0"
LOCAL_IP = os.getenv("MEURAL_LOCAL_IP", "192.168.132.139")
# Device: AndersonHome1, id=12867, alias=homer-223
LOCAL_BASE = f"http://{LOCAL_IP}/remote"

COGNITO_CLIENT_ID = "487bd4kvb1fnop6mbgk8gu5ibf"
COGNITO_REGION = "eu-west-1"


class MeuralCloud:
    def __init__(self):
        self.email = os.getenv("MEURAL_EMAIL")
        self.password = os.getenv("MEURAL_PASSWORD")
        self.token = None
        self.refresh_token = None
        self.session = requests.Session()

    def authenticate(self):
        """Authenticate via AWS Cognito and store JWT token."""
        client = boto3.client("cognito-idp", region_name=COGNITO_REGION)
        response = client.initiate_auth(
            ClientId=COGNITO_CLIENT_ID,
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": self.email, "PASSWORD": self.password},
        )
        auth = response["AuthenticationResult"]
        self.token = auth["AccessToken"]
        self.refresh_token = auth.get("RefreshToken", "")
        self.session.headers.update({
            "Authorization": f"Token {self.token}",
            "x-meural-api-version": "3",
        })
        print(f"[cloud] authenticated as {self.email}")
        return self.token

    def _request(self, method, path, **kwargs):
        resp = self.session.request(method, f"{CLOUD_BASE}/{path}", **kwargs)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", data)

    def get_user(self):
        return self._request("get", "user")

    def get_galleries(self):
        return self._request("get", "user/galleries", params={"count": 1000})

    def create_gallery(self, name, orientation="landscape"):
        return self._request("post", "galleries", json={"name": name, "orientation": orientation})

    def upload_image(self, image_path: Path, title: str = None):
        """Upload an image file to Meural cloud. Returns item data.
        NOTE: As of 2026, the cloud upload endpoint appears disabled (405).
        Use MeuralLocal.postcard() for direct device upload instead.
        """
        raise NotImplementedError("Cloud upload disabled by Meural. Use local postcard upload.")

    def add_item_to_gallery(self, gallery_id, item_id):
        return self._request("post", f"galleries/{gallery_id}/items/{item_id}")

    def get_devices(self):
        return self._request("get", "user/devices", params={"count": 1000})

    def sync_device(self, device_id):
        return self._request("post", f"devices/{device_id}/synchronize")

    def load_gallery_on_device(self, device_id, gallery_id):
        return self._request("post", f"devices/{device_id}/galleries/{gallery_id}")

    def get_device_galleries(self, device_id):
        return self._request("get", f"devices/{device_id}/galleries", params={"count": 1000})


class MeuralLocal:
    def __init__(self):
        self.base = LOCAL_BASE

    def get_galleries(self):
        resp = requests.get(f"{self.base}/get_galleries_json/", timeout=5)
        resp.raise_for_status()
        return resp.json().get("response", [])

    def get_current_item(self):
        resp = requests.get(f"{self.base}/get_item_json/", timeout=5)
        resp.raise_for_status()
        return resp.json().get("response", {})

    def next_item(self):
        resp = requests.get(f"{self.base}/control_command/next/", timeout=5)
        resp.raise_for_status()
        return resp.json()

    def prev_item(self):
        resp = requests.get(f"{self.base}/control_command/back/", timeout=5)
        resp.raise_for_status()
        return resp.json()

    def preview_image_url(self, url: str):
        """Temporarily display an image from a URL (no upload needed)."""
        resp = requests.get(
            f"{self.base}/control_command_post/change_item/",
            params={"url": url},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def set_gallery(self, gallery_id):
        resp = requests.get(
            f"{self.base}/control_command/set_playlist/{gallery_id}/",
            timeout=5,
        )
        resp.raise_for_status()
        return resp.json()

    def postcard(self, image_path: Path):
        """
        Upload an image directly to the device over local network.
        This is the supported way to push custom images as of 2026.
        Returns the response JSON.
        """
        with open(image_path, "rb") as f:
            resp = requests.post(
                f"http://{LOCAL_IP}/remote/postcard",
                files={"photo": (image_path.name, f, "image/jpeg")},
                timeout=30,
            )
        resp.raise_for_status()
        return resp.json()

    def reboot(self):
        resp = requests.get(f"{self.base}/control_command/reboot/", timeout=5)
        resp.raise_for_status()
        return resp.json()
