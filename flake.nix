{
  description = "Home Manager configurations";

  # noctalia ships prebuilt binaries; without these the C++ shell builds locally.
  # handy-computer: prebuilt Handy from upstream CI; only hits with upstream's exact nixpkgs pin (see inputs.handy).
  nixConfig = {
    extra-substituters = [
      "https://noctalia.cachix.org"
      "https://handy-computer.cachix.org"
      "https://crayonnova.cachix.org"
    ];
    extra-trusted-public-keys = [
      "noctalia.cachix.org-1:pCOR47nnMEo5thcxNDtzWpOxNFQsBRglJzxWPp3dkU4="
      "handy-computer.cachix.org-1:Sihzctn6DC0CJM5QeL+9nBEL3CL8c33m777C+eIv748="
      "crayonnova.cachix.org-1:UwQPn5wkMRgL8MQiusH8z9sFyI9SdeA9qQNEygXSUeY="
    ];
  };

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
    home-manager = {
      url = "github:nix-community/home-manager";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    niri = {
      url = "github:sodiboo/niri-flake";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    # v5+. Deliberately does NOT follow nixpkgs: overriding inputs changes the
    # derivation hash and misses the upstream cachix cache.
    noctalia = {
      url = "github:noctalia-dev/noctalia";
    };
    lightpanda = {
      url = "github:crayonnova/lightpanda-nix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    little-coder = {
      url = "github:crayonnova/little-coder";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    # Pinned to upstream's locked nixpkgs (46db2e0) so the handy-computer cachix
    # cache matches our derivation hash. Newer nixpkgs drops x86_64-darwin, which breaks eval.
    handy = {
      url = "github:cjpais/Handy";
      inputs.nixpkgs.url = "github:NixOS/nixpkgs/46db2e09e1d3f113a13c0d7b81e2f221c63b8ce9";
    };
    # OpenCode (Rune) desktop. No nixpkgs follows: its crayonnova cachix only hits with its own pin.
    opencode-rune.url = "github:crayonnova/opencode-rune";
  };

  outputs =
    inputs@{ nixpkgs, home-manager, ... }:
    let
      mkHome =
        {
          system,
          modules,
        }:
        home-manager.lib.homeManagerConfiguration {
          pkgs = import nixpkgs {
            inherit system;
            overlays = [ inputs.lightpanda.overlays.default ];
            config = {
              allowUnfree = true;
              permittedInsecurePackages = [
                "electron-39.8.10"
              ];
            };
          };
          extraSpecialArgs = { inherit inputs; };
          modules = [
            ./home.nix
            inputs.lightpanda.homeModules.default
            inputs.little-coder.homeModules.default
          ]
          ++ modules;
        };
    in
    {
      homeConfigurations = {
        "crayon@nixos" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/crayon.nix
            ./profiles/desktop.nix
          ];
        };

        "nova@nixos" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/nova.nix
            ./profiles/desktop.nix
          ];
        };

        "kaungminkhant@DESKTOP-JA8S7GL" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/kaungminkhant.nix
            ./profiles/desktop.nix
          ];
        };

        "crayon@nixie" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/crayon.nix
            ./profiles/desktop.nix
          ];
        };

        "crayon@nixoswsl" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/crayon.nix
            ./profiles/cli-dev.nix
          ];
        };

        "vscode@codespaces" = mkHome {
          system = "x86_64-linux";
          modules = [
            ./users/vscode.nix
            ./profiles/codespace.nix
          ];
        };
      };
    };
}
