{
  lib,
  config,
  pkgs,
  ...
}:
let
  home = config.home.homeDirectory;
in
{
  config = lib.mkIf config.myconfig.features.codingAgents {
    programs.pi-coding-agent.enable = true;
    programs.opencode.enable = true;
    home.file.".config/opencode/opencode.json".source =
      config.lib.file.mkOutOfStoreSymlink "${home}/dotfiles/stow/opencode/.config/opencode/opencode.json";

    home.file.".config/opencode/oh-my-openagent.jsonc".source =
      config.lib.file.mkOutOfStoreSymlink "${home}/dotfiles/stow/opencode/.config/opencode/oh-my-openagent.jsonc";

    programs.claude-code.enable = true;

    # Claude Code rewrites settings.json atomically: it resolves the symlink and
    # writes settings.json.tmp.* into the *resolved* directory. mkOutOfStoreSymlink
    # points through /nix/store/...-home-manager-files/.claude/, which is read-only,
    # so every settings read/write fails with EROFS (surfaced as a bogus "syntax
    # error"). Link straight to the dotfiles copy so the temp file lands somewhere
    # writable.
    home.activation.claudeSettingsLink = lib.hm.dag.entryAfter [ "writeBoundary" "linkGeneration" ] ''
      run mkdir -p "${home}/.claude"
      run ln -sfn \
        "${home}/dotfiles/stow/claude-code/.claude/settings.json" \
        "${home}/.claude/settings.json"
    '';

    programs.fabric-ai = {
      enable = true;
      enableBashIntegration = true;
    };

    home.packages = with pkgs; [
      ollama-vulkan
      graphify
      # aider-chat-full
    ];

    home.shellAliases = {
      ocd = "claude --dangerously-skip-permissions";
    };

    programs.antigravity-cli = {
      enable = true;
      permissions = {
        allow = [ "command(git)" ];
        deny = [ "command(rm -rf)" ];
        ask = [ "command(*)" ];
      };
      mutableSettings = true;
    };

    # programs.little-coder = {
    #   enable = false;
    #   defaultModel = "ollama/qwen3.5";
    #   extraEnvironment.OLLAMA_API_KEY = "noop";
    #   models.providers.ollama = {
    #     api = "openai-completions";
    #     baseUrl = "http://127.0.0.1:11434/v1";
    #     apiKey = "OLLAMA_API_KEY";
    #     models = [
    #       {
    #         id = "gemma4";
    #         name = "Gemma 4 (ollama)";
    #         contextWindow = 32768;
    #         maxTokens = 4096;
    #       }
    #       {
    #         id = "qwen3.5";
    #         name = "Qwen3.5 (ollama)";
    #         reasoning = true;
    #         contextWindow = 32768;
    #         maxTokens = 4096;
    #       }
    #     ];
    #   };
    # };
  };
}
