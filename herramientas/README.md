# Cómo conectar los equipos que usan la nube

## Samsung (SmartThings): aire y lavadora
Los tokens personales duran solo 24 horas, por eso se usa OAuth.
1. Instala SmartThings CLI (developer.smartthings.com/docs/sdks/cli).
2. Ejecuta `smartthings apps:create`, elige "OAuth-In App", permisos `r:devices:*` y `x:devices:*`,
   y como Redirect URI `https://localhost/callback`.
3. Guarda el Client ID y el Client Secret.
4. Ejecuta `uv run token_smartthings.py`. Haz una autorización distinta para cada driver
   (aire y lavadora): cada refresh_token sirve para uno solo.

## Bosch / Siemens (Home Connect)
1. Crea una cuenta en developer.home-connect.com y registra una aplicación con "Device Flow".
2. Ejecuta `uv run token_homeconnect.py`.

## LG (ThinQ)
Crea un token personal en https://connect-pat.lgthinq.com y pégalo al añadir el equipo.
