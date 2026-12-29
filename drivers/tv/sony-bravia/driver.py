import asyncio
import json
import os
from pybravia import BraviaClient

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        psk = datos["psk"]
        client = BraviaClient(ip, psk=psk)
        await client.connect()
        await client.disconnect()
        return {"ip": ip, "psk": psk}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        client = BraviaClient(credenciales["ip"], psk=credenciales["psk"])
        await client.connect()

        try:
            if accion == "encender":
                await client.turn_on()
                return
            if accion == "apagar":
                await client.turn_off()
                return

            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        await client.send_command(tecla)
                        await asyncio.sleep(0.15)
                await client.send_command(digitos["confirmar"])
                return

            tecla = self.commands["acciones"][accion]
            await client.send_command(tecla)
        finally:
            await client.disconnect()
