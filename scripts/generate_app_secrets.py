from pathlib import Path
import argparse
import re
import secrets
import string

try:
    Import("env")
except NameError:
    env = None

fn_app_secrets_ini = Path("./app_secrets.ini")
fn_wifi_qr_code_png = Path("./data/wifi_qr_code.png")
fn_app_url_qr_png = Path("./data/app_url_qr.png")


def build_flags_as_dict(env):
    build_flags = {}
    try:
        parsed = env.ParseFlags(env["BUILD_FLAGS"])
        cpp_defines = parsed.get("CPPDEFINES")
        build_flags = dict(cpp_defines)
    except Exception:
        pass
    return build_flags


def clean_app_secrets(target=None, source=None, env=None):
    fn_app_secrets_ini.unlink(missing_ok=True)


def generate_app_secrets(target=None, source=None, env=None, ap_pwd_length=None):
    if fn_app_secrets_ini.exists():
        print(
            f"ERROR: File '{fn_app_secrets_ini}' exists already, will not overwrite it. "
            "Run 'Delete Secrets' first (pio run -t app_secrets_clean)"
        )
        return 1  # Fail

    alphabet = string.ascii_letters + string.digits
    if ap_pwd_length is None and env is not None:
        ap_pwd_length = int(env.GetProjectOption("custom_ap_pwd_length"))
    if ap_pwd_length is None:
        ap_pwd_length = 20

    random_password = "".join(secrets.choice(alphabet) for _ in range(ap_pwd_length))
    fn_app_secrets_ini.write_text(
        f"""
[app_secrets]
build_flags=
    -D ACCESS_POINT_PSK='\"{random_password}\"'
"""
    )


def _read_access_point_psk_from_app_secrets():
    if not fn_app_secrets_ini.exists():
        raise FileNotFoundError(
            f"{fn_app_secrets_ini} does not exist. Run the secrets generator first."
        )

    contents = fn_app_secrets_ini.read_text()
    match = re.search(r'-D\s+ACCESS_POINT_PSK=\'"([^"]+)"\'', contents)
    if not match:
        raise RuntimeError(f"Could not find ACCESS_POINT_PSK in {fn_app_secrets_ini}")
    return match.group(1)


def generate_qr_codes(
    target=None,
    source=None,
    env=None,
    ssid=None,
    password=None,
    access_point_ip=None,
):
    import qrcode
    import wifi_qrcode_generator.generator

    if env is not None:
        build_flags = build_flags_as_dict(env)
        ssid = build_flags.get("ACCESS_POINT_ESSID", '"RopeSnap"').replace('"', "")
        password = build_flags.get("ACCESS_POINT_PSK", '""').replace('"', "")
        access_point_ip = re.sub(
            r"[^0-9.]", "", build_flags.get("ACCESS_POINT_IP", "IPAddress(192, 168, 4, 1)").replace(
                ",", "."
            )
        )
    else:
        ssid = ssid or "RopeSnap"
        password = password or _read_access_point_psk_from_app_secrets()
        access_point_ip = access_point_ip or "192.168.4.1"

    print("Instructions:")
    print()
    print(f"1) Scan QR-code to login to WIFI '{ssid}'")
    qr_code = wifi_qrcode_generator.generator.wifi_qrcode(
        ssid=ssid,
        hidden=False,
        authentication_type="WPA",
        password=password,
    )
    qr_code.print_ascii()
    qr_code.make_image().save(fn_wifi_qr_code_png)

    app_url = f"http://{access_point_ip}/"
    print()
    print(f"2) Scan QR-code to open the web application ({app_url})")
    qr_code = qrcode.QRCode()
    qr_code.add_data(app_url)
    qr_code.print_ascii()
    qr_code.make_image().save(fn_app_url_qr_png)


def _run_cli():
    parser = argparse.ArgumentParser(
        description="Manage app secrets and QR codes for esp32-load-tester"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("generate", help="Generate app_secrets.ini")
    subparsers.add_parser("clean", help="Delete app_secrets.ini")

    qr_parser = subparsers.add_parser("qr", help="Generate Wi-Fi and app URL QR codes")
    qr_parser.add_argument("--ssid", default="RopeSnap")
    qr_parser.add_argument("--password", default=None)
    qr_parser.add_argument("--ip", default="192.168.4.1")

    args = parser.parse_args()

    if args.command == "generate":
        return generate_app_secrets(None, None, None)
    if args.command == "clean":
        return clean_app_secrets(None, None, None)
    if args.command == "qr":
        return generate_qr_codes(
            None,
            None,
            None,
            ssid=args.ssid,
            password=args.password,
            access_point_ip=args.ip,
        )


if env is not None:
    env.AddCustomTarget(
        name="app_secrets_generate",
        dependencies=None,
        actions=[generate_app_secrets],
        title="Generate Secrets",
        description="Generate app_secrets.ini (access-point password, ...)",
    )

    env.AddCustomTarget(
        name="wifi_qr_code_generate",
        dependencies=None,
        actions=[generate_qr_codes],
        title="Generate Wifi QR",
        description=f"Generate two QR codes: Wifi credentials '{fn_wifi_qr_code_png}' and application URL '{fn_app_url_qr_png}'",
    )

    env.AddCustomTarget(
        name="app_secrets_clean",
        dependencies=None,
        actions=[clean_app_secrets],
        title="Delete Secrets",
        description="Delete app_secrets.ini",
    )
else:
    if __name__ == "__main__":
        _run_cli()
