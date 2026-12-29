import asyncio
import json
import os
import paho.mqtt.client as mqtt
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _crear_cliente(self, ip: str, usuario: str, clave: str) -> mqtt.Client:
        client = mqtt.Client()
        client.username_pw_set(usuario, clave)
        client.connect(ip, 36669, 10)
        return client

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        usuario = datos.get("usuario", "hisenseservice")
        clave = datos.get("clave", "multimqttservice")

        client = self._crear_cliente(ip, usuario, clave)
        client.disconnect()
        return {"ip": ip, "mac": mac, "usuario": usuario, "clave": clave}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            send_magic_packet(credenciales["mac"])
            return

        client = self._crear_cliente(
            credenciales["ip"],
            credenciales["usuario"],
            credenciales["clave"]
        )
        topic = "/remoteapp/tv/remote_service/MiDomotica/actions/sendkey"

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
            client.publish(topic, cmd["tecla"])
        finally:
            client.disconnect()
