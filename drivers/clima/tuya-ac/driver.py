import asyncio
import json
import os
import tinytuya

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)
        self.conexiones = {}
        self.turno = asyncio.Lock()

    def _dispositivo(self, creds: dict):
        return tinytuya.OutletDevice(
            dev_id=creds["device_id"],
            address=creds["ip"],
            local_key=creds["local_key"],
            version=float(creds.get("version", 3.3))
        )

    async def vincular(self, datos: dict) -> dict:
        # cada equipo usa una versión del protocolo: se prueba cuál responde
        for version in (3.3, 3.4, 3.5):
            dev = self._dispositivo({**datos, "version": version})
            dev.set_socketTimeout(3)
            estado = await asyncio.to_thread(dev.status)
            if "Error" not in estado:
                return {"ip": datos["ip"], "device_id": datos["device_id"],
                        "local_key": datos["local_key"], "version": version}
        raise ConnectionError(f"Error Tuya: {estado['Error']}")

    def _enviar(self, credenciales: dict, accion: str, valor):
        """Usa la conexión abierta; si se cayó, reconecta una vez."""
        equipo = credenciales["device_id"]
        for intento in (1, 2):
            dev = self.conexiones.get(equipo)
            if dev is None:
                dev = self._dispositivo(credenciales)
                dev.set_socketPersistent(True)
                dev.set_socketTimeout(3)
                self.conexiones[equipo] = dev
            rango = self.commands["rango_temperatura"]
            escala = rango.get("escala", 1)
            if accion in ("fijar_temperatura", "subir_temperatura", "bajar_temperatura"):
                if accion == "fijar_temperatura":
                    nuevo = int(valor)
                else:
                    dps = dev.status().get("dps", {})
                    actual = int(dps.get(str(rango["dp"]), 22 * escala)) // escala
                    paso = rango["paso"] if accion == "subir_temperatura" else -rango["paso"]
                    nuevo = actual + paso
                dp, dato = rango["dp"], max(rango["min"], min(rango["max"], nuevo)) * escala
            else:
                cmd = self.commands["acciones"][accion]
                dp, dato = cmd["dp"], cmd["valor"]
            respuesta = dev.set_value(dp, dato)
            if not (isinstance(respuesta, dict) and respuesta.get("Error")):
                return
            dev.close()
            self.conexiones.pop(equipo, None)
        raise ConnectionError(f"Error Tuya: {respuesta['Error']}")

    def _leer(self, credenciales: dict) -> bool | None:
        try:
            dato = self._dispositivo(credenciales).status().get("dps", {}).get("1")
        except Exception:
            return None
        return None if dato is None else bool(dato)

    async def estado(self, credenciales: dict) -> bool | None:
        """True encendido, False apagado, None si no se sabe."""
        async with self.turno:
            return await asyncio.to_thread(self._leer, credenciales)

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        async with self.turno:  # una orden a la vez
            await asyncio.to_thread(self._enviar, credenciales, accion, valor)
