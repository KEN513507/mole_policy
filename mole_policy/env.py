# env.py
# MoleEnv: 探索木と爆弾分布生成
import numpy as np
import random



## 重複定義削除、下側MoleEnvにself.contract追加
# 探索木ノード
class TreeNode:
    def __init__(self, node_id, depth, is_goal=False, is_bomb=False):
        self.id = node_id
        self.depth = depth
        self.children = []
        self.is_goal = is_goal
        self.is_bomb = is_bomb

class MoleEnv:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.state = None
        self.hp = cfg.get('init_hp', 100)
        self.max_depth = cfg.get('max_depth', 6)
        self.n_branch = cfg.get('n_branch', 2)
        self.n_bombs = cfg.get('n_bombs', 3)
        self.hint_noise = cfg.get('hint_noise', 0.2)
        self.contract = self.cfg.get('contract', {})
        self.goal = 0
        self.tree = self._generate_tree()
        self.bombs = set()
        self._place_bombs(self.tree)
        self.current_node = self.tree
        self.reset()

    def _generate_tree(self):
        # 完全n分木（深さmax_depth）＋bomb_prob制御
        def build(node_id, depth):
            is_goal = (depth == self.max_depth)
            node = TreeNode(node_id, depth, is_goal=is_goal)
            if depth < self.max_depth:
                for i in range(self.n_branch):
                    child_id = f"{node_id}-{i}"
                    child = build(child_id, depth + 1)
                    # 爆弾生成（契約で確率制御）
                    bomb_prob = self.contract.get("bomb_prob", 0.2)
                    # ゴール階層には絶対に爆弾を置かない
                    if child.depth < self.max_depth and not child.is_goal:
                        child.is_bomb = random.random() < bomb_prob
                    node.children.append(child)
            return node
        return build("root", 0)

## 下側MoleEnv重複定義を削除

    def _place_bombs(self, node):
        # ゴール階層未満のみ爆弾配置
        if node.depth < self.max_depth and not node.is_goal:
            if random.random() < self.cfg.get("bomb_prob", 0.15):
                node.is_bomb = True
                self.bombs.add(node.id)
        for c in node.children:
            self._place_bombs(c)

    def reset(self, seed=None):
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
        self.hp = self.cfg.get('init_hp', 100)
        self.current_node = self.tree
    # 爆弾配置は初期化時のみ
        self.state = {"depth": 0, "hp": self.hp, "node_id": self.current_node.id}
        return self.state


    def step(self, action):
        done = False
        info = {}
        reward = -1
        if action == "dig":
            # 分岐掘削
            if not self.current_node.children:
                done = True
                info['goal'] = self.current_node.is_goal
                reward = 100 if self.current_node.is_goal else -10
            else:
                next_node = random.choice(self.current_node.children)
                self.current_node = next_node
                if next_node.id in self.bombs:
                    reward = -50
                    self.hp -= 30
                    info['bomb_hit'] = True
                else:
                    reward = -1
                    self.hp -= 10
                if next_node.is_goal:
                    reward = 100
                    done = True
                    info['goal'] = True
        elif action == "scan":
            # 部分観測hint（ノイズ付き爆弾検知）
            bomb_near = any(c.id in self.bombs for c in self.current_node.children)
            hint = bomb_near if random.random() > self.hint_noise else not bomb_near
            info['hint'] = hint
            reward = -2
            self.hp -= 2
        elif action == "return":
            done = True
            info['return'] = True
        if self.hp <= 0:
            done = True
            info['dead'] = True
        # 状態更新
        depth = self._node_depth(self.current_node)
        self.state = {"depth": depth, "hp": self.hp, "node_id": self.current_node.id}
        return self.state, reward, done, info

    def _node_depth(self, node):
        # rootからの深さ
        def dfs(n, d):
            if n == node:
                return d
            for c in n.children:
                res = dfs(c, d+1)
                if res is not None:
                    return res
            return None
        return dfs(self.tree, 0)

    def available_actions(self, state):
        actions = ["dig"]
        if self.hp < 30:
            actions += ["scan", "return"]
        return actions

    def apply_contract(self, contract: dict):
        # 契約によるパラメータ変更
        self.hp += contract.get('hp', 0)
        self.goal += contract.get('r_goal', 0)
        # 爆弾確率調整は省略（雛形）
