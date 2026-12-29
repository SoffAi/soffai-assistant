import asyncio
import base64
import json
import os
import ssl
import websockets
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _armar_url(self, ip: str, token: str | None = None) -> str:
        app_b64 = base64.b64encode(b"MiDomotica").decode()
        url = f"wss://{ip}:8002/api/v2/channels/samsung.remote.control?name={app_b64}"
        if token:
            url += f"&token={token}"
        return url

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        ssl_ctx = ssl._create_unverified_context()

        async with websockets.connect(self._armar_url(ip), ssl=ssl_ctx) as ws:
            respuesta = json.loads(await ws.recv())
            token = respuesta.get("data", {}).get("token")
            return {"ip": ip, "mac": mac, "token": token}

    async def _enviar_tecla(self, ws, tecla: str):
        mensaje = {
            "method": "ms.remote.control",
            "params": {
                "Cmd": "Click",
                "DataOfCmd": tecla,
                "Option": "false",
                "TypeOfRemote": "SendRemoteKey"
            }
        }
        await ws.send(json.dumps(mensaje))

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            send_magic_packet(credenciales["mac"])
            return

        ssl_ctx = ssl._create_unverified_context()
        url = self._armar_url(credenciales["ip"], credenciales.get("token"))

        async with websockets.connect(url, ssl=ssl_ctx) as ws:
            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        await self._enviar_tecla(ws, tecla)
                        await asyncio.sleep(0.15)
                await self._enviar_tecla(ws, digitos["confirmar"])
                return

            cmd = self.commands["acciones"][accion]
            await self._enviar_tecla(ws, cmd["tecla"])
