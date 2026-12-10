{
  lib,
  config,
  pkgs,
  inputs,
  ...
}:
{
  config = lib.mkIf config.myconfig.features.desktop {
    gtk.iconTheme = {
      name = "Papirus-Dark";
      package = pkgs.papirus-icon-theme;
    };

    # Desktop shell/configuration shared by all local GUI setups.
    programs.wezterm = {
      enable = true;
      enableBashIntegration = false;
    };

    programs.yt-dlp.enable = true;

    home.file.".wezterm.lua" = lib.mkIf config.programs.wezterm.enable {
      source = config.lib.file.mkOutOfStoreSymlink "${config.home.homeDirectory}/dotfiles/stow/wezterm/.wezterm.lua";
    };

    home.packages = lib.optionals config.myconfig.features.software (
      with pkgs;
      [
        spotify
        google-chrome
        obsidian
        vlc
        webtorrent_desktop
        steam
        wootility
        logseq
        mupdf
        firefox
        ungoogled-chromium
        smassh
        jellyfin-desktop
        # grayjay - TODO: build erro
        # stremio-linux-shell
        keet
        # termshark
        # wireshark
        bandwhich
        vencord
        discord
        authenticator
        ffmpeg
        slurp
        wf-recorder
        # handbrake - TODO: ffmpeg error
        blanket
        gnome-sound-recorder
        rustdesk
        wtype
      ]
      ++ [
        inputs.handy.packages.${pkgs.stdenv.hostPlatform.system}.default
        inputs.opencode-rune.packages.${pkgs.stdenv.hostPlatform.system}.default
      ]
    );

    nixpkgs.overlays = [
      (final: prev: {
        steam = prev.steam.override {
          extraArgs = "-cef-disable-gpu-compositing";
        };
      })
    ];

    programs.brave = {
      enable = config.myconfig.features.software;
    };

    programs.obs-studio = {
      enable = config.myconfig.features.software;
      plugins = [ pkgs.obs-studio-plugins.obs-backgroundremoval ];
    };

    programs.vesktop = {
      enable = config.myconfig.features.software;
    };
  };
}
