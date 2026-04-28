{
  description = "Development shell for esp32-load-tester";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
        "x86_64-darwin"
        "aarch64-darwin"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f system);
    in
    {
      devShells = forAllSystems (system:
        let
          pkgs = import nixpkgs { inherit system; };
          pyPkgs = pkgs.python3Packages;

          wifiQrcodeGenerator = pyPkgs.buildPythonPackage rec {
            pname = "wifi-qrcode-generator";
            version = "1.0.1";
            format = "wheel";
            doCheck = false;

            src = pkgs.fetchurl {
              url = "https://files.pythonhosted.org/packages/14/30/627b23a1dbb2b5c62674f0526b3e9747bf6aab8a52bad446308ba5278306/wifi_qrcode_generator-1.0.1-py3-none-any.whl";
              hash = "sha256-ydeSRBcsllSHB/Ue8EClL0WeLPI/JkLFPOp+x15Itvg=";
            };

            propagatedBuildInputs = with pyPkgs; [
              qrcode
              pillow
            ];
          };

          pythonEnv = pkgs.python3.withPackages (ps: with ps; [
            pip
            setuptools
            wheel
            qrcode
            pillow
            wifiQrcodeGenerator
          ]);
        in
        {
          default = pkgs.mkShell {
            packages = [
              pkgs.platformio
              pkgs.nodejs_22
              pkgs.git
              pkgs.just
              pythonEnv
            ];

            shellHook = ''
              export PIO_DISABLE_UPDATE_CHECK=1
              export PYTHONPATH="${pythonEnv}/${pkgs.python3.sitePackages}${PYTHONPATH:+:$PYTHONPATH}"
              echo "esp32-load-tester dev shell ready"
              echo "- PlatformIO: $(platformio --version)"
              echo "- Node: $(node --version)"
              echo "- Python: $(python --version)"
            '';
          };
        });
    };
}
