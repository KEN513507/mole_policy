
---

# 🎯 改訂版 スケルトン構成と実装進行プラン

## 📁 現行ディレクトリ構造（維持）

```
MOLE_POLICY/
├── main.py
├── env.py
├── agent.py
├── reward.py
├── contracts.py
├── visualizer.py
├── config.json
├── assets/
│   ├── img/
│   └── sfx/
└── tests/
    ├── test_env.py
    ├── test_agent.py
    └── test_integration.py
```

---

## 🧩 改修予定ポイント

### 1️⃣ visualizer.py — HPバー脈動と危険演出

```python
# visualizer.py（追加部分）
def render(self, env, s, info):
    self.surface.fill((20, 20, 40))
    hp_ratio = s["hp"] / 100
    depth_ratio = s["depth"] / env.max_depth
    brightness = 50 + int(150 * (1 - depth_ratio))
    self.surface.fill((brightness, brightness, brightness))

    # 脈動エフェクト
    pulse = math.sin(pygame.time.get_ticks() / 300.0) * 0.1 + 1.0
    hp_width = int(200 * hp_ratio * pulse)

    hp_color = (int(255*(1-hp_ratio)), int(255*hp_ratio), 50)
    pygame.draw.rect(self.surface, hp_color, (30, 30, hp_width, 20))

    # 危険時に赤いオーバーレイ
    if s["hp"] < 30:
        overlay = pygame.Surface(self.surface.get_size())
        overlay.set_alpha(50)
        overlay.fill((255, 0, 0))
        self.surface.blit(overlay, (0, 0))

    text = self.font.render(
        f"Depth:{s['depth']} HP:{s['hp']:.1f}", True, (255, 255, 255)
    )
    self.surface.blit(text, (20, 60))
    pygame.display.flip()
```

---

### 2️⃣ agent.py — Q値統計可視化

```python
# agent.py（追加）
def get_stats(self):
    if not self.q_table:
        return {"q_table_size": 0, "avg_q": 0.0, "max_q": 0.0}
    values = list(self.q_table.values())
    return {
        "q_table_size": len(values),
        "avg_q": sum(values) / len(values),
        "max_q": max(values)
    }
```

---

### 3️⃣ main.py — 統計出力

```python
# main.py 改修
for episode in range(3):
    ...
    stats = agent.get_stats()
    print(f"[Ep {episode+1}] Reward:{total_reward:.2f} | "
          f"Q-entries:{stats['q_table_size']} | AvgQ:{stats['avg_q']:.2f}")
```

---

## ⚙️ PowerShell テスト & レビューコマンド

```powershell
# 1️⃣ 仮想環境の準備
cd MOLE_POLICY
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install pygame pytest

# 2️⃣ テスト実行
pytest tests\test_env.py -v
pytest tests\test_agent.py -v
pytest tests\test_integration.py -v

# 3️⃣ 実行テスト
python main.py
```

出力例:

```
🎮 Starting MOLE POLICY under contract: cautious
[Ep 1] Reward:-18.20 | Q-entries:32 | AvgQ:-1.43
[Ep 2] Reward:27.00  | Q-entries:54 | AvgQ:-0.81
[Ep 3] Reward:45.70  | Q-entries:70 | AvgQ:0.93
```

---

## 🧠 ToDo チェックリスト

| 優先 | 内容              | 時間  | 目的      |
| -- | --------------- | --- | ------- |
| 🔥 | HPバー脈動 & オーバーレイ | 15分 | UX演出A級  |
| 🔥 | Q値統計出力          | 15分 | 教育性＋1点  |
| ⚡  | 探索木環境(後日)       | 1時間 | 多様な状態空間 |
| ⚡  | Hint導入          | 1時間 | 部分観測訓練  |
| 🧠 | CSVログ出力         | 30分 | データ分析用  |

---

## 🏁 最終レビュー (A- 期待値)

| 項目     | 変更後スコア            |
| ------ | ----------------- |
| UX演出   | 10/15             |
| Q学習実装  | 13/15             |
| 教育的可視化 | 9/10              |
| 報酬成形   | 8/10              |
| 契約     | 9/10              |
| 構造整備   | 15/15             |
| 総合     | **85/100 (A-) ✅** |

---
