import json
import os
import aiohttp

BASE_URL = "https://he.services"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _headers(self, creds: dict) -> dict:
        return {
            "id-token": creds["id_token"],
            "cognito-token": creds["cognito_token"],
            "Content-Type": "application/json"
        }

    async def vincular(self, datos: dict) -> dict:
        creds = {
            "mac": datos["mac"],
            "id_token": datos["id_token"],
            "cognito_token": datos["cognito_token"]
        }
        url = f"{BASE_URL}/context?macAddress={creds['mac']}&applianceType=WM"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self._headers(creds), timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("Credenciales o MAC de hOn inválidas")
        return creds

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        headers = self._headers(credenciales)

        if accion == "consultar_estado":
            url = f"{BASE_URL}/context?macAddress={credenciales['mac']}&applianceType=WM"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=10) as resp:
                    data = await resp.json()
                    params = data.get("payload", {}).get("shadow", {}).get("parameters", {})
                    return {
                        "estado": params.get("machMode", {}).get("parNewVal"),
                        "fase": params.get("prPhase", {}).get("parNewVal"),
                        "minutos_restantes": params.get("remainingTimeMM", {}).get("parNewVal")
                    }

        cmd = self.commands["acciones"][accion]
        url = f"{BASE_URL}/send"
        payload = {
            "macAddress": credenciales["mac"],
            "commandName": cmd["comando"],
            "applianceOptions": {},
            "programName": "PROGRAM",
            "ancillaryParameters": {},
            "parameters": cmd["parametros"],
            "transactionId": f"{credenciales['mac']}_soffai"
        }
        async with aiohttp.ClientSession() as session:
            await session.post(url, headers=headers, json=payload)
