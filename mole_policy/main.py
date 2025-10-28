from __future__ import annotations
import json
import time
import sys
import argparse
import pygame
from visualizer import Visualizer
from env import MoleEnv
from agent import QAgent
from dataclasses import dataclass, asdict
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, Optional

# ── オプション描画(pygame)の有無 ─────────────────────────────
try:
    import pygame  # type: ignore
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False

# ── 外部モジュール(後続ファイルで実装予定) ───────────────────
# 期待する最小インタフェースだけコメントで明示

import pygame
import sys
from env import MoleEnv
from visualizer import Visualizer

def main():
    pygame.init()
    cfg = {
        "max_depth": 5,
        "branching_factor": 3,
        "width": 800,
        "height": 600,
        "world_width": 4000,
        "world_height": 3000,
    }
    screen = pygame.display.set_mode((cfg["width"], cfg["height"]))
    pygame.display.set_caption("MOLE POLICY Demo")

    env = MoleEnv(cfg)
    viz = Visualizer(cfg, screen)

    clock = pygame.time.Clock()
    running = True

    s = {"node_id": env.tree.id if hasattr(env, "tree") else "root", "depth": 0, "hp": 70}
    info = {}

    # 現在のノード参照
    current_node = env.tree if hasattr(env, "tree") else None

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    # スペースキーで子ノードに移動（最初の子）
                    if current_node and current_node.children:
                        current_node = current_node.children[0]
                        s["node_id"] = current_node.id
                        s["depth"] += 1

        # カメラはモグラ座標に追従
        if current_node:
            viz.camera_x, viz.camera_y = viz._calc_camera(*viz._node_pos_cache.get(current_node.id, (viz.width//2, viz.height//2)))

        viz.draw(env, s, info)
        clock.tick(30)  # 30fpsで更新

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
    human_intervention_hp_threshold: float = 0.3  # HP 30% 未満で介入UI
    cli_mode: bool = False  # pygameが無い/サーバ環境向け
    # ここに将来のスライダー初期値等を追加

def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return AppConfig(**{**asdict(AppConfig()), **data})
    return AppConfig()

# ── アプリ状態 ───────────────────────────────────────────────
class AppState(Enum):
    INIT = auto()
    READY = auto()
    RUNNING = auto()
    PAUSED = auto()
    ENDED = auto()
    ERROR = auto()

# ── メインアプリ ────────────────────────────────────────────
class GameApp:
    def __init__(self, cfg: AppConfig):
        self.cfg = cfg
        self.state: AppState = AppState.INIT
        self.clock = None
        self.screen = None
        self.env: Optional[MoleEnv] = None
        self.agent: Optional[QAgent] = None
        self.visualizer: Optional[Visualizer] = None

        self.cur_state = None
        self.cur_info: Dict[str, Any] = {}
        self.episode_start_time: float = 0.0
        self.done: bool = False
        self.total_reward: float = 0.0

        # 依存チェック
        if not _DEPS_OK:
            self.state = AppState.ERROR

    # 初期化
    def init_system(self) -> None:
        if self.state is AppState.ERROR:
            return
        # 画面
        if not self.cfg.cli_mode and PYGAME_AVAILABLE:
            pygame.init()
            self.clock = pygame.time.Clock()
            self.screen = pygame.display.set_mode((self.cfg.width, self.cfg.height))
            pygame.display.set_caption(self.cfg.title)
        # 環境・エージェント
        self.env = MoleEnv(cfg=asdict(self.cfg))
        self.agent = QAgent(cfg=asdict(self.cfg))
        # 契約適用
        contract = CONTRACTS.get(self.cfg.contract_name, {})
        self.env.apply_contract(contract)
        # 可視化
        self.visualizer = Visualizer(cfg=asdict(self.cfg), surface=self.screen if PYGAME_AVAILABLE else None)
        self.state = AppState.READY

    # エピソード開始
    def new_episode(self) -> None:
        assert self.env is not None
        self.total_reward = 0.0
        self.done = False
        self.episode_start_time = time.time()
        self.cur_state = self.env.reset(seed=self.cfg.seed)
        self.cur_info = {"message": "episode_start"}
        if self.visualizer:
            self.visualizer.notify("episode_start", {"contract": self.cfg.contract_name})
        self.state = AppState.RUNNING

    # 入力処理（最小）
    def handle_input(self) -> None:
        if self.cfg.cli_mode or not PYGAME_AVAILABLE:
            return  # CLIは現状スケルトン
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.state = AppState.ENDED
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:  # リスタート
                    self.new_episode()
                elif event.key == pygame.K_SPACE:  # 介入トリガ
                    self.cur_info["human_intervention"] = True
                elif event.key == pygame.K_p:
                    self.state = AppState.PAUSED if self.state == AppState.RUNNING else AppState.RUNNING

                # エピソード終了後、SPACE/ESCキー入力待ち＋3秒タイムアウト
                if PYGAME_AVAILABLE and self.screen:
                    end_time = time.time() + 3.0
                    waiting = True
                    while waiting:
                        for event in pygame.event.get():
                            if event.type == pygame.QUIT:
                                waiting = False
                            elif event.type == pygame.KEYDOWN:
                                if event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                                    waiting = False
                        self.render()
                        if time.time() > end_time:
                            waiting = False
                        self.clock.tick(30)
                return 0
    def update(self, dt: float) -> None:
        if self.state != AppState.RUNNING or self.done:
            return
        assert self.env is not None and self.agent is not None

        # タイムアウト(30秒制限)
        elapsed = time.time() - self.episode_start_time
        if elapsed > self.cfg.episode_time_limit_sec:
            self.done = True
            self.cur_info["timeout"] = True
            self.state = AppState.ENDED
            if self.visualizer:
                self.visualizer.notify("timeout")
            return

        # 利用可能行動を取得し、エージェントが選択
        actions = self.env.available_actions(self.cur_state)
        action = self.agent.act(self.cur_state, actions)

        # ステップ
        next_state, r_env, done, info = self.env.step(action)

        # 介入があれば微小報酬バイアス（δ_human）
        delta_human = 0.0
        if self.cur_info.get("human_intervention"):
            # 実装側でHPや状況を見て値を変える想定
            delta_human = info.get("delta_human", 0.0)
            self.cur_info["human_intervention"] = False

        # 報酬成形（r' = r + γΦ(s') - Φ(s)）
        gamma = info.get("gamma", 0.95)
        r_shaped = shaped_reward(
            r_env,
            potential(self.cur_state),
            potential(next_state),
            gamma,
        )
        r_total = r_shaped + delta_human
        self.total_reward += r_total

        # 学習通知
        self.agent.observe(self.cur_state, action, r_total, next_state, done, delta_human=delta_human)

        # 状態更新
        self.cur_state = next_state
        self.done = done
        self.cur_info = info

        # エピソード終了通知
        if self.done:
            self.state = AppState.ENDED
            if self.visualizer:
                self.visualizer.notify("episode_end", {"total_reward": self.total_reward})

    # 描画
    def render(self) -> None:
        if self.cfg.cli_mode or not PYGAME_AVAILABLE:
            # CLIデグレード: 標準出力に最小情報だけ
            sys.stdout.write(
                f"\rstate={self.state.name} total_reward={self.total_reward:.2f} "
                f"done={self.done}        "
            )
            sys.stdout.flush()
            return
        assert self.visualizer is not None and self.env is not None
        self.screen.fill((8, 8, 12))
        self.visualizer.draw(self.env, self.cur_state, self.cur_info)
        pygame.display.flip()

    # 終了処理
    def shutdown(self) -> None:
        if PYGAME_AVAILABLE:
                print("[main] 実行終了。ウィンドウを閉じるにはESCを押してください。")
                running = True
                while running:
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT or (
                            event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                        ):
                            running = False
                    pygame.time.wait(100)
                pygame.quit()

    # メインループ
    def run(self) -> int:
        if self.state is AppState.ERROR:
            print("[main] 依存モジュールの読み込みに失敗しました。後続ファイル(env/agent/reward/...)を実装して再実行してください。")
            print(f"[main] ImportError: {_IMPORT_ERR}")
            return 1

        self.init_system()
        self.new_episode()

        if self.cfg.cli_mode or not PYGAME_AVAILABLE:
            # シンプルCLIループ（概念検証用）
            try:
                while self.state not in (AppState.ENDED, AppState.ERROR):
                    self.handle_input()
                    self.update(dt=0.05)
                    self.render()
                    time.sleep(0.05)
                print("\n[main] 終了")
                return 0
            finally:
                self.shutdown()

        # pygame ループ
        try:
            while self.state not in (AppState.ENDED, AppState.ERROR):
                self.handle_input()
                dt_ms = self.clock.tick(self.cfg.fps) if self.clock else 16
                self.update(dt=dt_ms / 1000.0)
                self.render()

            # エピソード終了後、SPACE/ESCキー入力待ち＋3秒タイムアウト
            if PYGAME_AVAILABLE and self.screen:
                end_time = time.time() + 3.0
                waiting = True
                while waiting:
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT:
                            waiting = False
                        elif event.type == pygame.KEYDOWN:
                            if event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                                waiting = False
                    self.render()
                    if time.time() > end_time:
                        waiting = False
                    self.clock.tick(30)
            return 0
        finally:
            self.shutdown()

# ── 起動 ────────────────────────────────────────────────────
if __name__ == "__main__":
    cfg = load_config()
    # コマンドライン引数による簡易切替
    if "--cli" in sys.argv:
        cfg.cli_mode = True
    if "--edu" in sys.argv:
        cfg.educational_mode = True
    if "--contract" in sys.argv:
        try:
            idx = sys.argv.index("--contract")
            cfg.contract_name = sys.argv[idx + 1]
        except Exception:
            pass

    app = GameApp(cfg)
    sys.exit(app.run())
