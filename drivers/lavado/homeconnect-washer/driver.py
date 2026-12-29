import json
import os
import aiohttp

BASE_URL = "https://home-connect.com"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _headers(self, token: str) -> dict:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.bsh.sdk.v1+json",
            "Content-Type": "application/vnd.bsh.sdk.v1+json"
        }

    async def vincular(self, datos: dict) -> dict:
        ha_id = datos["ha_id"]
        token = datos["access_token"]
        url = f"{BASE_URL}/{ha_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self._headers(token), timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("haId o Access Token de Home Connect inválido")
        return {"ha_id": ha_id, "access_token": token}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        ha_id = credenciales["ha_id"]
        headers = self._headers(credenciales["access_token"])

        async with aiohttp.ClientSession() as session:
            if accion == "consultar_estado":
                url = f"{BASE_URL}/{ha_id}/status"
                async with session.get(url, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    estados = {
                        item["key"].split(".")[-1]: item["value"]
                        for item in data.get("data", {}).get("status", [])
                    }
                    return estados

            cmd = self.commands["acciones"][accion]

            if cmd["tipo"] == "setting":
                url = f"{BASE_URL}/{ha_id}/settings/{cmd['key']}"
                payload = {"data": {"key": cmd["key"], "value": cmd["value"]}}
                await session.put(url, headers=headers, json=payload)

            elif cmd["tipo"] == "command":
                url = f"{BASE_URL}/{ha_id}/commands/{cmd['key']}"
                payload = {"data": {"key": cmd["key"], "value": cmd["value"]}}
                await session.put(url, headers=headers, json=payload)

            elif cmd["tipo"] == "program":
                url = f"{BASE_URL}/{ha_id}/programs/selected"
                payload = {"data": {"key": cmd["key"]}}
                await session.put(url, headers=headers, json=payload)
