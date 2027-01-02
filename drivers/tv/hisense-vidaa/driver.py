import asyncio
import json
import os
import ssl
import threading
import paho.mqtt.client as mqtt
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _conectar(self, ip: str, usuario: str, clave: str) -> mqtt.Client:
        """Espera a que la TV acepte. Según el modelo, usa TLS o no."""
        error = None
        for tls in (True, False):
            client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            client.username_pw_set(usuario, clave)
            if tls:
                client.tls_set(cert_reqs=ssl.CERT_NONE)  # certificado propio de la TV
                client.tls_insecure_set(True)
            listo = threading.Event()
            codigos = []

            def al_conectar(c, datos, marcas, codigo, props):
                codigos.append(codigo)
                listo.set()

            client.on_connect = al_conectar
            try:
                client.connect(ip, 36669, 10)
                client.loop_start()
                if listo.wait(4) and not codigos[0].is_failure:
                    return client
                error = codigos[0] if codigos else "sin respuesta"
            except OSError as e:
                error = e
            client.loop_stop()
        raise ConnectionError(f"La TV Hisense rechazó la conexión: {error}")

    def _cerrar(self, client: mqtt.Client):
        client.disconnect()
        client.loop_stop()

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        usuario = datos.get("usuario", "hisenseservice")
        clave = datos.get("clave", "multimqttservice")

        client = await asyncio.to_thread(self._conectar, ip, usuario, clave)
        self._cerrar(client)
        return {"ip": ip, "mac": mac, "usuario": usuario, "clave": clave}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            send_magic_packet(credenciales["mac"])
            return

        client = await asyncio.to_thread(
            self._conectar, credenciales["ip"], credenciales["usuario"], credenciales["clave"])
        topic = "/remoteapp/tv/remote_service/SoffAi/actions/sendkey"

        try:
            if accion == "canal" and valor is not None:
                digitos = self.commands["digitos"]
                for caracter in str(valor):
                    tecla = digitos.get(caracter)
                    if tecla:
                        client.publish(topic, tecla)
                        await asyncio.sleep(0.15)
                client.publish(topic, digitos["confirmar"])
                return

            cmd = self.commands["acciones"][accion]
            client.publish(topic, cmd["tecla"]).wait_for_publish(3)
        finally:
            self._cerrar(client)
