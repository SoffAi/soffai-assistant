import json
import os
import uuid
import aiohttp

BASE_URL = "https://lgthinq.com"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _headers(self, creds: dict) -> dict:
        return {
            "Authorization": f"Bearer {creds['access_token']}",
            "x-api-key": "VGhpblEyLjAgU0VSVklDRQ==",
            "x-country-code": creds.get("pais", "CL"),
            "x-language-code": "es-CL",
            "x-message-id": str(uuid.uuid4()),
            "x-client-id": creds.get("client_id", "soffai-assistant-client"),
            "Content-Type": "application/json"
        }

    async def vincular(self, datos: dict) -> dict:
        creds = {
            "device_id": datos["device_id"],
            "access_token": datos["access_token"],
            "pais": datos.get("pais", "CL"),
            "client_id": datos.get("client_id", str(uuid.uuid4()))
        }
        url = f"{BASE_URL}/{creds['device_id']}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self._headers(creds), timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("Token o Device ID de LG ThinQ inválido")
        return creds

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        headers = self._headers(credenciales)

        if accion == "consultar_estado":
            url = f"{BASE_URL}/{credenciales['device_id']}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    snap = data["result"]["snapshot"]["washerDryer"]
                    return {
                        "estado": snap.get("state"),
                        "ciclo": snap.get("course"),
                        "minutos_restantes": snap.get("remainTimeMinute")
                    }

        cmd = self.commands["acciones"][accion]
        url = f"{BASE_URL}/{credenciales['device_id']}/control-sync"
        payload = {
            "ctrlKey": cmd["ctrlKey"],
            "command": cmd["comando"],
            "dataKey": cmd["dataKey"],
            "dataValue": cmd["dataValue"]
        }
        async with aiohttp.ClientSession() as session:
            await session.post(url, headers=headers, json=payload)
