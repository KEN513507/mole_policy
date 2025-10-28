# agent.py
# モグラの意思決定を担当（Q学習を想定、現状ランダム行動）

import random
from typing import Any, List


class QAgent:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.q_table = {}  # (state, action) -> Q値
        self.epsilon = cfg.get("epsilon", 0.1)
        self.alpha = cfg.get("alpha", 0.1)
        self.gamma = cfg.get("gamma", 0.95)

    def _state_key(self, state):
        # 状態をハッシュ可能なキーに変換（depth, hpを粗視化）
        if isinstance(state, dict):
            return (state.get("depth", 0), state.get("hp", 0) // 10)
        elif isinstance(state, tuple):
            # 旧形式（depth, 0）
            return (state[0], 10)
        return (0, 10)

    def act(self, state, actions):
        key = self._state_key(state)
        # ε-greedy
        if random.random() < self.epsilon:
            return random.choice(actions)
        q_values = {a: self.q_table.get((key, a), 0.0) for a in actions}
        return max(q_values, key=q_values.get)

    def observe(self, s, a, r, s_next, done, delta_human=0.0):
        key = self._state_key(s)
        key_next = self._state_key(s_next)
        old_q = self.q_table.get((key, a), 0.0)
        max_q_next = max([self.q_table.get((key_next, a_next), 0.0)
                          for a_next in ["dig", "scan", "return"]])
        td_target = r + delta_human + (0 if done else self.gamma * max_q_next)
        self.q_table[(key, a)] = old_q + self.alpha * (td_target - old_q)
