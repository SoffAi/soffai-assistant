import asyncio
import json
import os
import tempfile
from androidtvremote2 import AndroidTVRemote

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def iniciar_pin(self, ip: str) -> dict:
        cert_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        key_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pem")
        cert_file.close()
        key_file.close()

        remote = AndroidTVRemote("MiDomotica", cert_file.name, key_file.name, ip)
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

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".pem") as cf:
            cf.write(credenciales["cert"])
            cert_path = cf.name
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".pem") as kf:
            kf.write(credenciales["key"])
            key_path = kf.name

        try:
            remote = AndroidTVRemote("MiDomotica", cert_path, key_path, credenciales["ip"])
            await remote.async_connect()

            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        remote.send_key_command(tecla)
                        await asyncio.sleep(0.15)
                remote.send_key_command(digitos["confirmar"])
            else:
                tecla = self.commands["acciones"][accion]
                remote.send_key_command(tecla)

            remote.disconnect()
        finally:
            os.remove(cert_path)
            os.remove(key_path)

