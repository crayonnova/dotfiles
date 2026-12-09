{
  lib,
  config,
  pkgs,
  ...
}:
{
  config = lib.mkIf config.myconfig.features.devtools {
    # Auto-start the Lightpanda CDP server on 127.0.0.1:9222 as a user service.
    services.lightpanda.enable = true;

    # Development-specific tools and configurations
    programs.zed-editor = {
      enable = true;
    };

    programs.neovim = {
      enable = true;
      vimAlias = true;
      viAlias = true;
      withRuby = false;
      withPython3 = false;
      defaultEditor = true;
      # Might need to disable if LazyVim is not in use
      sideloadInitLua = true;
      extraPackages = with pkgs; [
        imagemagick
        rust-analyzer
        lua-language-server
        vscode-js-debug
        (writeShellScriptBin "codelldb" ''
          exec ${vscode-extensions.vadimcn.vscode-lldb}/share/vscode/extensions/vadimcn.vscode-lldb/adapter/codelldb "$@"
        '')
      ];
    };

    home.file.".config/nvim" = {
      source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/stow/nvim/.config/nvim";
      recursive = true;
    };

    programs.git = {
      enable = true;
      settings = {
        user = {
          name = "crayonnova";
          email = "kaungminkhant.dev@gmail.com";
        };
        alias = {
          glg = "log --oneline --graph";
        };
        extraConfig = {
          init = {
            defaultBranch = "main";
          };
          push = {
            autoSetupRemote = true;
          };
          pull = {
            rebase = true;
          };
        };
      };
    };

    programs.gh = {
      enable = true;
      settings = {
        editor = "nvim";
        git_protocol = "https";
      };
      gitCredentialHelper.enable = true;
    };

    programs.gh-dash.enable = true;

    programs.lazygit = {
      enable = true;
      settings = {
        gui = {
          pageSize = 20;
          scrollHeight = 2;
          theme = {
            activeBorderColor = [
              "blue"
              "bold"
            ];
            inactiveBorderColor = [ "white" ];
          };
        };
        git = {
          autoFetch = true;
          branch = {
            logOrder = "date-order";
          };
        };
      };
    };

    programs.bun = {
      enable = true;
    };


    programs.dbeaver.enable = true;

    programs.herdr.enable = true;

    # Herdr / herdr-app may rewrite config files atomically via temp file + rename
    # in the resolved directory. Link straight to the dotfiles copies so writes
    # don't land in the read-only Nix store.
    home.activation.herdrConfigLink = lib.hm.dag.entryAfter [ "writeBoundary" "linkGeneration" ] ''
      run mkdir -p "${config.home.homeDirectory}/.config/herdr" "${config.home.homeDirectory}/.config/herdr-app"
      run ln -sfn \
        "${config.home.homeDirectory}/dotfiles/stow/herdr/.config/herdr/config.toml" \
        "${config.home.homeDirectory}/.config/herdr/config.toml"
      run ln -sfn \
        "${config.home.homeDirectory}/dotfiles/stow/herdr/.config/herdr-app/settings.json" \
        "${config.home.homeDirectory}/.config/herdr-app/settings.json"
      run ln -sfn \
        "${config.home.homeDirectory}/dotfiles/stow/herdr/.config/herdr-app/keys.json" \
        "${config.home.homeDirectory}/.config/herdr-app/keys.json"
    '';

    programs.yazi = {
      enable = true;
      enableBashIntegration = true;
      shellWrapperName = "y";
    };

    home.file.".config/yazi" = {
      source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/stow/yazi/.config/yazi";
    };

    home.file.".config/.bunfig.toml" = {
      source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/stow/bun/.config/.bunfig.toml";
    };

    home.packages = with pkgs; [
      vscode-extensions.vadimcn.vscode-lldb
      awscli2
      cloudflared
      navi
      tldr
      nix-output-monitor
      lightpanda
      whois
      herdr-desktop
    ];

    home.sessionVariables = {
      EDITOR = "nvim";
      CODELLDB_PATH = "${pkgs.vscode-extensions.vadimcn.vscode-lldb}/share/vscode/extensions/vadimcn.vscode-lldb/adapter/codelldb";
      LIBLLDB_PATH = "${pkgs.vscode-extensions.vadimcn.vscode-lldb}/share/vscode/extensions/vadimcn.vscode-lldb/lldb/lib/liblldb.so";
    };
  };
}
