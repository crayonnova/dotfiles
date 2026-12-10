{
  description = "Home Manager configurations";

  # noctalia ships prebuilt binaries; without these the C++ shell builds locally.
  nixConfig = {
    extra-substituters = [ "https://noctalia.cachix.org" ];
    extra-trusted-public-keys = [
      "noctalia.cachix.org-1:pCOR47nnMEo5thcxNDtzWpOxNFQsBRglJzxWPp3dkU4="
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
    # Pinned to 26.05: its bun2nix formatter evaluates every system, and nixpkgs 26.11 dropped x86_64-darwin, which breaks evaluation.
    handy = {
      url = "github:cjpais/Handy";
      inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";
    };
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
