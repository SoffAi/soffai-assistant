import json
import os
import aiohttp

BASE_URL = "https://fitbit.com"

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _headers(self, token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    async def vincular(self, datos: dict) -> dict:
        token = datos["access_token"]
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{BASE_URL}/1/user/-/profile.json", headers=self._headers(token), timeout=10) as resp:
                if resp.status != 200:
                    raise ConnectionError("Access Token de Fitbit inválido")
        return {"access_token": token}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        headers = self._headers(credenciales["access_token"])
        async with aiohttp.ClientSession() as session:
            if accion == "consultar_estado":
                res = {}
                async with session.get(f"{BASE_URL}{self.commands['endpoints']['pasos']}", headers=headers) as r:
                    if r.status == 200:
                        data = await r.json()
                        res["pasos"] = data.get("summary", {}).get("steps")
                async with session.get(f"{BASE_URL}{self.commands['endpoints']['frecuencia_cardiaca']}", headers=headers) as r:
                    if r.status == 200:
                        data = await r.json()
                        intraday = data.get("activities-heart-intraday", {}).get("dataset", [])
                        if intraday:
                            res["frecuencia_cardiaca"] = intraday[-1]["value"]
                return res
