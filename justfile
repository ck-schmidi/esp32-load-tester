set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

# Default: show the available recipes.
default:
    @just --list

help:
    @just --list

# PlatformIO / firmware
build pio_env="esp32":
    [ -f app_secrets.ini ] || nix develop --command python scripts/generate_app_secrets.py generate
    nix develop --command pio run -e {{pio_env}}

clean pio_env="esp32":
    nix develop --command pio run -e {{pio_env}} -t clean
    rm -rf data/www data/wifi_qr_code.png data/app_url_qr.png

buildfs pio_env="esp32":
    [ -f app_secrets.ini ] || nix develop --command python scripts/generate_app_secrets.py generate
    if [ "{{pio_env}}" = "esp32" ]; then nix develop --command just web-build {{pio_env}}; fi
    nix develop --command pio run -e {{pio_env}} -t buildfs

uploadfs pio_env="esp32":
    nix develop --command pio run -e {{pio_env}} -t uploadfs

upload pio_env="esp32":
    nix develop --command pio run -e {{pio_env}} -t upload

monitor pio_env="esp32":
    nix develop --command pio device monitor -e {{pio_env}}

flash pio_env="esp32":
    just buildfs {{pio_env}}
    just uploadfs {{pio_env}}
    just upload {{pio_env}}

# Local secrets and QR codes
secrets:
    nix develop --command python scripts/generate_app_secrets.py generate

secrets-clean:
    nix develop --command python scripts/generate_app_secrets.py clean

qr:
    nix develop --command python scripts/generate_app_secrets.py qr

# Web interface
web-dev:
    nix develop --command bash -lc 'cd web_interface && ([ -d node_modules ] || npm install) && npm run dev'

web-build pio_env="esp32":
    nix develop --command bash -lc 'cd web_interface && ([ -d node_modules ] || npm install)'
    nix develop --command pio run -e {{pio_env}} -t web_if_build

web-lint:
    nix develop --command bash -lc 'cd web_interface && ([ -d node_modules ] || npm install) && npm run lint'
