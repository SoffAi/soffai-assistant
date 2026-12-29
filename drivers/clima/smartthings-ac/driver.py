import json
import os
import aiohttp

BASE_URL = "https://smartthings.com"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        headers = {"Authorization": f"Bearer {datos['token']}"}
        url = f"{BASE_URL}/{datos['device_id']}/status"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("Token o Device ID de SmartThings inválido")
        return {"device_id": datos["device_id"], "token": datos["token"]}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        headers = {"Authorization": f"Bearer {credenciales['token']}"}
        url = f"{BASE_URL}/{credenciales['device_id']}/commands"
        rango = self.commands["rango_temperatura"]

        async with aiohttp.ClientSession() as session:
            if accion == "fijar_temperatura" and valor is not None:
                temp = max(rango["min"], min(rango["max"], int(valor)))
                cmd_payload = {
                    "component": "main",
                    "capability": "thermostatCoolingSetpoint",
                    "command": "setCoolingSetpoint",
                    "arguments": [temp]
                }
            elif accion in ("subir_temperatura", "bajar_temperatura"):
                async with session.get(f"{BASE_URL}/{credenciales['device_id']}/status", headers=headers) as st:
                    data = await st.json()
                    actual = int(data["components"]["main"]["thermostatCoolingSetpoint"]["coolingSetpoint"]["value"])
                nuevo = actual + rango["paso"] if accion == "subir_temperatura" else actual - rango["paso"]
                temp = max(rango["min"], min(rango["max"], nuevo))
                cmd_payload = {
                    "component": "main",
                    "capability": "thermostatCoolingSetpoint",
                    "command": "setCoolingSetpoint",
                    "arguments": [temp]
                }
            else:
                cmd = self.commands["acciones"][accion]
                cmd_payload = {
                    "component": "main",
                    "capability": cmd["capability"],
                    "command": cmd["command"],
                    "arguments": cmd["arguments"]
                }

            await session.post(url, headers=headers, json={"commands": [cmd_payload]})
