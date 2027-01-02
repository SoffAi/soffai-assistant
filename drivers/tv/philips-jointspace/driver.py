import asyncio
import json
import os
import aiohttp
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        url = f"http://{ip}:1925/6/system"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=5) as resp:
                if resp.status != 200:
                    raise ConnectionError("No se encontró un TV Philips JointSpace en esa IP")
        return {"ip": ip, "mac": mac}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            send_magic_packet(credenciales["mac"])
            return

        url = f"http://{credenciales['ip']}:1925/6/input/key"

        async with aiohttp.ClientSession(raise_for_status=True) as session:
            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        await session.post(url, json={"key": tecla})
                        await asyncio.sleep(0.15)
                await session.post(url, json={"key": digitos["confirmar"]})
                return

            cmd = self.commands["acciones"][accion]
            await session.post(url, json={"key": cmd["valor"]})
