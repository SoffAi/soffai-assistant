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
        url = f"{BASE_URL}/{credenciales['device_id']}/control-sync"
        rango = self.commands["rango_temperatura"]
        headers = self._headers(credenciales)

        async with aiohttp.ClientSession() as session:
            if accion == "fijar_temperatura" and valor is not None:
                temp = max(rango["min"], min(rango["max"], int(valor)))
                payload = {
                    "ctrlKey": "basicCtrl",
                    "command": "Set",
                    "dataKey": "airState.tempState.target",
                    "dataValue": temp
                }
            elif accion in ("subir_temperatura", "bajar_temperatura"):
                async with session.get(f"{BASE_URL}/{credenciales['device_id']}", headers=headers) as st:
                    data = await st.json()
                    actual = int(data["result"]["snapshot"]["airState.tempState.target"])
                nuevo = actual + rango["paso"] if accion == "subir_temperatura" else actual - rango["paso"]
                temp = max(rango["min"], min(rango["max"], nuevo))
                payload = {
                    "ctrlKey": "basicCtrl",
                    "command": "Set",
                    "dataKey": "airState.tempState.target",
                    "dataValue": temp
                }
            else:
                cmd = self.commands["acciones"][accion]
                payload = {
                    "ctrlKey": cmd["ctrlKey"],
                    "command": cmd["comando"],
                    "dataKey": cmd["dataKey"],
                    "dataValue": cmd["dataValue"]
                }

            await session.post(url, headers=headers, json=payload)
