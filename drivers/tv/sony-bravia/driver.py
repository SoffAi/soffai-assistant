import asyncio
import json
import os
from pybravia import BraviaClient
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        psk = datos["psk"]
        client = BraviaClient(ip, mac=datos.get("mac"))
        try:
            await client.connect(psk=psk)
        finally:
            await client.disconnect()
        return {"ip": ip, "mac": datos.get("mac", ""), "psk": psk}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        client = BraviaClient(credenciales["ip"], mac=credenciales.get("mac") or None)
        if accion == "encender":  # apagada puede no contestar: primero Wake-on-LAN
            try:
                await client.connect(psk=credenciales["psk"])
            except Exception:
                if not credenciales.get("mac"):
                    raise
                send_magic_packet(credenciales["mac"])
                await client.disconnect()
                return
        else:
            await client.connect(psk=credenciales["psk"])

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
            if not await client.send_command(tecla):
                raise ValueError(f"La TV no admite la tecla {tecla}")
        finally:
            await client.disconnect()
