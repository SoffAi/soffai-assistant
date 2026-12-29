import asyncio
import base64
import json
import os
import ssl
import websockets
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        self.conexiones = {}
        self.turno = asyncio.Lock()
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _armar_url(self, ip: str, token: str | None = None) -> str:
        nombre = base64.b64encode(b"SoffAi").decode()
        url = f"wss://{ip}:8002/api/v2/channels/samsung.remote.control?name={nombre}"
        return f"{url}&token={token}" if token else url

    async def _conectar(self, ip: str, token: str | None = None):
        """Abre la conexión y espera a que la TV diga que está lista."""
        ws = await websockets.connect(self._armar_url(ip, token),
                                      ssl=ssl._create_unverified_context())
        evento = json.loads(await asyncio.wait_for(ws.recv(), 30))
        if evento.get("event") != "ms.channel.connect":
            await ws.close()
            raise ConnectionError(f"La TV rechazó la conexión: {evento.get('event')}")
        return ws, evento.get("data", {}).get("token", token)

    async def vincular(self, datos: dict) -> dict:
        ws, token = await self._conectar(datos["ip"])
        await ws.close()
        return {"ip": datos["ip"], "mac": datos["mac"], "token": token}

    async def _vaciar(self, ws):
        """Lee y descarta los avisos de la TV para que la conexión no se atasque."""
        try:
            async for _ in ws:
                pass
        except websockets.ConnectionClosed:
            pass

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

        if accion == "canal" and valor is not None:
            digitos = self.commands["digitos"]
            teclas = [digitos[c] for c in str(valor) if c in digitos]
            teclas.append(digitos["confirmar"])
        else:
            teclas = [self.commands["acciones"][accion]["tecla"]]

        ip = credenciales["ip"]
        async with self.turno:  # una orden a la vez
            for tecla in teclas:
                for intento in (1, 2):
                    try:
                        if ip not in self.conexiones:
                            ws, _ = await self._conectar(ip, credenciales.get("token"))
                            self.conexiones[ip] = ws
                            asyncio.create_task(self._vaciar(ws))
                        await self._enviar_tecla(self.conexiones[ip], tecla)
                        break
                    except websockets.ConnectionClosed:
                        self.conexiones.pop(ip, None)  # se cerró: reconectar
                        if intento == 2:
                            raise
                await asyncio.sleep(0.12)
