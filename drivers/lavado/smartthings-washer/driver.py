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

        if accion == "consultar_estado":
            url = f"{BASE_URL}/{credenciales['device_id']}/status"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    estado_op = data["components"]["main"]["washerOperatingState"]
                    return {
                        "estado": estado_op["machineState"]["value"],
                        "fase": estado_op["washerJobState"]["value"],
                        "tiempo_fin": estado_op.get("completionTime", {}).get("value")
                    }

        cmd = self.commands["acciones"][accion]
        url = f"{BASE_URL}/{credenciales['device_id']}/commands"
        payload = {
            "commands": [{
                "component": "main",
                "capability": cmd["capability"],
                "command": cmd["command"],
                "arguments": cmd["arguments"]
            }]
        }
        async with aiohttp.ClientSession() as session:
            await session.post(url, headers=headers, json=payload)
