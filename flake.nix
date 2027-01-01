{
  description = "AION-STUDIO dev shell (gratis, riproducibile)";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-24.11";
  outputs = { self, nixpkgs }: let
    pkgs = nixpkgs.legacyPackages.x86_64-linux;
  in {
    devShells.x86_64-linux.default = pkgs.mkShell {
      packages = [ pkgs.python312 pkgs.nodejs_22 pkgs.ffmpeg pkgs.godot_4 pkgs.blender ];
      shellHook = "echo AION dev shell: python/node/ffmpeg/godot/blender pronti";
    };
  };
}
