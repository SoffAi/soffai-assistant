import asyncio
import json
import os
import tempfile
from androidtvremote2 import AndroidTVRemote

class Driver:
    def __init__(self):
        self.conexiones = {}
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def iniciar_pin(self, ip: str) -> dict:
        cert_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        key_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        cert_file.close()
        key_file.close()

        remote = AndroidTVRemote("SoffAi", cert_file.name, key_file.name, ip)
        await remote.async_generate_cert_if_missing()
        await remote.async_start_pairing()
        return {"remote": remote, "cert_path": cert_file.name, "key_path": key_file.name}

    async def vincular(self, datos: dict) -> dict:
        sesion = datos["sesion"]
        pin = datos["pin"]
        ip = datos["ip"]

        await sesion["remote"].async_finish_pairing(pin)

        with open(sesion["cert_path"], "r", encoding="utf-8") as f:
            cert_pem = f.read()
        with open(sesion["key_path"], "r", encoding="utf-8") as f:
            key_pem = f.read()

        os.remove(sesion["cert_path"])
        os.remove(sesion["key_path"])
        return {"ip": ip, "cert": cert_pem, "key": key_pem}

    async def _conectar(self, credenciales: dict):
        rutas = []
        for parte in ("cert", "key"):
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".pem") as f:
                f.write(credenciales[parte])
                rutas.append(f.name)
        try:
            remote = AndroidTVRemote("SoffAi", rutas[0], rutas[1], credenciales["ip"])
            await remote.async_connect()
            return remote
        finally:
            for ruta in rutas:
                os.remove(ruta)

    async def _tecla(self, credenciales: dict, tecla: str):
        ip = credenciales["ip"]
        for intento in (1, 2):
            try:
                if ip not in self.conexiones:
                    self.conexiones[ip] = await self._conectar(credenciales)
                self.conexiones[ip].send_key_command(tecla)
                return
            except Exception:
                anterior = self.conexiones.pop(ip, None)
                if anterior:
                    anterior.disconnect()
                if intento == 2:
                    raise

    async def estado(self, credenciales: dict) -> bool | None:
        ip = credenciales["ip"]
        if ip not in self.conexiones:
            self.conexiones[ip] = await self._conectar(credenciales)
        for _ in range(20):  # el estado llega justo después de conectar
            if self.conexiones[ip].is_on is not None:
                break
            await asyncio.sleep(0.1)
        return self.conexiones[ip].is_on

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        # POWER alterna: solo se envía si hace falta
        if accion in ("encender", "apagar") and await self.estado(credenciales) is (accion == "encender"):
            return
        if accion == "canal" and valor is not None:
            digitos = self.commands["digitos"]
            teclas = [digitos[c] for c in str(valor) if c in digitos] + [digitos["confirmar"]]
        else:
            teclas = [self.commands["acciones"][accion]]
        for tecla in teclas:
            await self._tecla(credenciales, tecla)
            await asyncio.sleep(0.12)
