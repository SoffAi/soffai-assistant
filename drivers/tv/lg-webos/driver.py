import asyncio
import json
import os
from aiowebostv import WebOsClient
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        client = WebOsClient(ip)
        await client.connect()
        client_key = client.client_key
        await client.disconnect()
        return {"ip": ip, "mac": mac, "client_key": client_key}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            send_magic_packet(credenciales["mac"])
            return

        client = WebOsClient(credenciales["ip"], client_key=credenciales["client_key"])
        await client.connect()

        try:
            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        await client.button(tecla)
                        await asyncio.sleep(0.15)
                await client.button(digitos["confirmar"])
                return

            cmd = self.commands["acciones"][accion]
            if cmd["tipo"] == "uri":
                destino = cmd["destino"].removeprefix("ssap://")  # la librería ya lo antepone
                if destino == "audio/setMute":  # alterna, como el control remoto
                    await client.set_mute(not client.tv_state.muted)
                elif destino == "system/turnOff":  # al apagarse no siempre contesta
                    await client.command("request", destino)
                else:
                    await client.request(destino, cmd.get("payload"))
            elif cmd["tipo"] == "boton":
                await client.button(cmd["tecla"])
        finally:
            await client.disconnect()
