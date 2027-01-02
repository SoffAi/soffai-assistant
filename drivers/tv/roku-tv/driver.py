import asyncio
import json
import os
import urllib.parse
import aiohttp

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        async with aiohttp.ClientSession() as session:
            async with session.get(f"http://{ip}:8060/query/device-info", timeout=5) as resp:
                if resp.status != 200:
                    raise ConnectionError("No se encontró un dispositivo Roku en esa IP")
        return {"ip": ip}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        base_url = f"http://{credenciales['ip']}:8060/keypress"

        async with aiohttp.ClientSession(raise_for_status=True) as session:
            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        tecla_codificada = urllib.parse.quote(tecla)
                        await session.post(f"{base_url}/{tecla_codificada}")
                        await asyncio.sleep(0.15)
                await session.post(f"{base_url}/{digitos['confirmar']}")
                return

            tecla = self.commands["acciones"][accion]
            await session.post(f"{base_url}/{tecla}")
