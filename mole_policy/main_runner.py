from main import GameApp, load_config

if __name__ == "__main__":
    cfg = load_config()
    cfg.cli_mode = False  # pygame可視化モード
    app = GameApp(cfg)
    app.run()
