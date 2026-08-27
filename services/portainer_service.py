import urllib.request
import urllib.error
from config import Config


class PortainerService:

    @staticmethod
    def restart_container(endpoint_id: int, container_id: str) -> None:
        if not Config.PORTAINER_URL or not Config.PORTAINER_TOKEN:
            raise Exception(
                "Portainer not configured: set PORTAINER_URL and PORTAINER_TOKEN env vars"
            )
        url = (
            f"{Config.PORTAINER_URL}/api/endpoints/{endpoint_id}"
            f"/docker/containers/{container_id}/restart"
        )
        req = urllib.request.Request(url, method='POST')
        req.add_header('X-API-Key', Config.PORTAINER_TOKEN)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status not in (200, 204):
                    raise Exception(f"Portainer restart failed: HTTP {resp.status}")
        except urllib.error.HTTPError as e:
            raise Exception(f"Portainer restart failed: HTTP {e.code} {e.reason}")
        except urllib.error.URLError as e:
            raise Exception(f"Portainer unreachable: {e.reason}")
