"""Obtiene el refresh_token de SmartThings. Uso: uv run token_smartthings.py"""
import base64
import json
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

API = "https://api.smartthings.com/oauth/"


def main():
    client_id = input("Client ID: ").strip()
    secreto = input("Client secret: ").strip()
    vuelta = input("Redirect URI [https://localhost/callback]: ").strip() or "https://localhost/callback"
    consulta = urlencode({"client_id": client_id, "response_type": "code",
                          "redirect_uri": vuelta, "scope": "r:devices:* x:devices:*"})
    print("\nAbre esto, inicia sesión y autoriza:\n" + API + "authorize?" + consulta)
    print("\nEl navegador puede mostrar un error de página: es normal.")
    pegada = input("Pega la dirección completa a la que te llevó: ").strip()
    codigo = parse_qs(urlparse(pegada).query)["code"][0]
    datos = urlencode({"grant_type": "authorization_code", "client_id": client_id,
                       "code": codigo, "redirect_uri": vuelta}).encode()
    auth = base64.b64encode(f"{client_id}:{secreto}".encode()).decode()
    with urlopen(Request(API + "token", datos, {"Authorization": f"Basic {auth}"}), timeout=20) as r:
        print("\nrefresh_token:", json.load(r)["refresh_token"])


if __name__ == "__main__":
    main()
