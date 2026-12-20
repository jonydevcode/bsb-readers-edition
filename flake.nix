{
  description = "Berean Standard Bible reader edition";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  outputs = { nixpkgs, ... }: let
    system = "x86_64-linux";
    pkgs = nixpkgs.legacyPackages.${system};
  in {
    devShells.${system}.default = pkgs.mkShell {
      packages = [
        (pkgs.python3.withPackages (p: [ p.lxml ]))
        pkgs.epubcheck
        pkgs.ruff
      ];
    };
  };
}
