# contracts.py
# 方策契約: ゲーム難易度や性格を決めるパラメータ

CONTRACTS = {
    "cautious": {"risk": 0.3, "hp_loss_rate": 0.8},
    "greedy": {"risk": 0.7, "hp_loss_rate": 1.2},
    "chaotic": {"risk": 1.0, "hp_loss_rate": 1.5},
}
