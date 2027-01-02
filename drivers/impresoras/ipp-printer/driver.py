import json
import mimetypes
import os
from pyipp import IPP
from pyipp.enums import IppOperation

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _uri(self, ip: str, ruta: str = "/ipp/print") -> str:
        return f"ipp://{ip}:631{ruta}"

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        ruta = datos.get("ruta_ipp", "/ipp/print")
        async with IPP(self._uri(ip, ruta)) as ipp:
            impresora = await ipp.printer()
            return {
                "ip": ip,
                "ruta_ipp": ruta,
                "modelo": impresora.info.name
            }

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        uri = self._uri(credenciales["ip"], credenciales.get("ruta_ipp", "/ipp/print"))

        async with IPP(uri) as ipp:
            if accion == "consultar_estado":
                impresora = await ipp.printer()
                tintas = {}
                for marker in impresora.markers:
                    tintas[marker.name] = {
                        "nivel_porcentaje": marker.level,
                        "tipo": marker.marker_type
                    }
                return {
                    "modelo": impresora.info.name,
                    "estado": impresora.state.printer_state,
                    "mensajes": impresora.state.reasons,
                    "consumibles": tintas
                }

            if accion == "imprimir_archivo" and valor:
                if not isinstance(valor, dict):
                    valor = {"ruta_archivo": str(valor).strip().strip('"')}
                ruta_archivo = valor["ruta_archivo"]
                tipo_mime = valor.get("mime") or mimetypes.guess_type(ruta_archivo)[0] or "application/octet-stream"
                with open(ruta_archivo, "rb") as f:
                    datos_doc = f.read()

                await ipp.execute(
                    IppOperation.PRINT_JOB,
                    {
                        "operation-attributes-tag": {
                            "requesting-user-name": "SoffAi",
                            "job-name": os.path.basename(ruta_archivo),
                            "document-format": tipo_mime
                        },
                        "data": datos_doc
                    }
                )
                return {"enviado": True, "archivo": os.path.basename(ruta_archivo)}

            raise ValueError(f"Acción no soportada en impresora: {accion}")
