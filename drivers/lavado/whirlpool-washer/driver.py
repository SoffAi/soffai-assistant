import json
import os
import aiohttp

BASE_URL = "https://whrcloud.eu"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _headers(self, token: str) -> dict:
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    async def vincular(self, datos: dict) -> dict:
        said = datos["said"]
        token = datos["access_token"]
        url = f"{BASE_URL}/appliance/{said}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self._headers(token), timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("SAID o Access Token de Whirlpool inválido")
        return {"said": said, "access_token": token}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        said = credenciales["said"]
        headers = self._headers(credenciales["access_token"])

        async with aiohttp.ClientSession() as session:
            if accion == "consultar_estado":
                url = f"{BASE_URL}/appliance/{said}"
                async with session.get(url, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    attrs = data.get("attributes", {})
                    return {
                        "estado": attrs.get("WashCavity_OpStatusState", {}).get("value"),
                        "segundos_restantes": attrs.get("WashCavity_TimeStatusEstTimeRemaining", {}).get("value")
                    }

            cmd = self.commands["acciones"][accion]
            url = f"{BASE_URL}/appliance/command"
            payload = {
                "body": {cmd["atributo"]: cmd["valor"]},
                "header": {"said": said, "command": "setAttributes"}
            }
            await session.post(url, headers=headers, json=payload)
