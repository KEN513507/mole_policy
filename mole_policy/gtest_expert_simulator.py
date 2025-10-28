# -*- coding: utf-8 -*-
"""
MOLE POLICY: Echoes of the Deep (ver.3.0 prototype)
====================================================

このスクリプトは従来の「探索木可視化ツール」を破棄し、
新しいゲームデザイン指針に沿って再構築したプレイアブル・プロトタイプである。

- プレイヤーは「設計」「観察」「介入」「結果」のフェーズを巡回する。
- 各アルゴリズムには人格（セリフ）を付与し、介入タイミングに倫理的ジレンマを仕込む。
- 「契約」システムでリスク／リターンを制御し、探索環境がプレイヤーに応じて変化する。
- すべての HUD/ログは日本語化し、AI 教材としてのメッセージも残す。

本コードはアーキテクチャ再設計の核を示すものであり、今後の拡張を前提とした土台である。
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Dict, Iterable, List, Optional, Tuple

import pygame

# ============================================================
# 基本設定
# ============================================================
WIDTH, HEIGHT = 1600, 900
FPS = 60
BG_COLOR = (12, 14, 18)
PANEL_COLOR = (26, 30, 40)
EDGE_COLOR = (70, 80, 95)
EDGE_VISITED_COLOR = (150, 130, 205)
GOAL_COLOR = (120, 255, 140)
TRAP_COLOR = (255, 110, 110)
FRONTIER_COLOR = (110, 185, 255)
CLOSED_COLOR = (170, 170, 170)
CURRENT_COLOR = (255, 220, 120)
TEXT_COLOR = (225, 230, 245)
PATH_COLOR = (240, 240, 255)
NODE_COLOR = (210, 220, 235)

TREE_DEPTH = 6
BRANCH_RANGE = (2, 4)
BASE_TRAP_PROB = 0.18

# ============================================================
# Enumerations / Data Models
# ============================================================


class Phase(Enum):
    DESIGN = auto()
    OBSERVE = auto()
    INTERVENE = auto()
    RESOLVE = auto()


class Algorithm(Enum):
    BFS = auto()
    DFS = auto()
    GREEDY = auto()
    ASTAR = auto()


@dataclass
class Persona:
    algorithm: Algorithm
    title: str
    description: str
    quotes: Dict[str, str]  # keys: start, success, failure, intervene


PERSONAS: Dict[Algorithm, Persona] = {
    Algorithm.BFS: Persona(
        Algorithm.BFS,
        "慎重な地質学者",
        "安全を最優先し、周囲の情報を十分に集めてから進む方策。",
        {
            "start": "「焦るな。周囲の情報を集めてから掘ろう。」",
            "success": "「計画通りだ。静かに終わらせよう。」",
            "failure": "「慎重さが足りなかったのか……。」",
            "intervene": "「設計者、君の声が聞こえる。」",
        },
    ),
    Algorithm.DFS: Persona(
        Algorithm.DFS,
        "狂信的な深掘り屋",
        "とにかく深く。最奥でしか真実は得られないと信じている。",
        {
            "start": "「下へ、さらに下へ。真実は深淵に眠る。」",
            "success": "「見たか、深淵は応えてくれた！」",
            "failure": "「深さこそ正義のはずだったのに……。」",
            "intervene": "「邪魔をするな！ ……いや、助けてくれるのか？」",
        },
    ),
    Algorithm.GREEDY: Persona(
        Algorithm.GREEDY,
        "一攫千金の冒険家",
        "最も甘い匂いのする場所を追うが、罠にかかりやすい。",
        {
            "start": "「匂うぞ、宝の匂いだ！」",
            "success": "「やった！ 直感は裏切らない！」",
            "failure": "「ぐっ……罠だったか。だが次は避けられる。」",
            "intervene": "「指示か？ ……いいだろう、賭けに乗る。」",
        },
    ),
    Algorithm.ASTAR: Persona(
        Algorithm.ASTAR,
        "統合思考体",
        "経験と予見を調和させる思考。冷静さの中に熱を秘める。",
        {
            "start": "「経験が私を導き、予測が私を支える。」",
            "success": "「Φの流れが静まった。これでいい。」",
            "failure": "「計算には狂いがなかった。……環境が歪んだのか？」",
            "intervene": "「介入を確認。共に最適を描き直そう。」",
        },
    ),
}


class ContractName(Enum):
    NONE = auto()
    GREED_OF_DEPTH = auto()
    ECHO_OF_SILENCE = auto()
    BLIND_PROPHET = auto()
    ENTROPY_PACT = auto()


@dataclass
class Contract:
    name: ContractName
    title: str
    gain_text: str
    cost_text: str
    description: str

    def apply_to(self, config: "ScenarioConfig") -> None:
        """Modify configuration in-place."""
        if self.name is ContractName.NONE:
            return
        if self.name is ContractName.GREED_OF_DEPTH:
            config.goal_reward_multiplier = 3.0
            config.deep_bias += 0.45
            config.surface_bias -= 0.2
        elif self.name is ContractName.ECHO_OF_SILENCE:
            config.radar_noise_scale *= 0.5
            config.hp_decay_multiplier *= 2.0
        elif self.name is ContractName.BLIND_PROPHET:
            config.hint_visibility = False
            config.greedy_bias += 0.25
        elif self.name is ContractName.ENTROPY_PACT:
            config.fake_reward_penalty *= 0.6
            config.phi_reward_enabled = False


CONTRACTS: List[Contract] = [
    Contract(
        ContractName.NONE,
        "契約なし",
        "環境は中立。純粋な方策比較に集中できる。",
        "特筆すべき代償はない。",
        "初心者向けの標準設定。",
    ),
    Contract(
        ContractName.GREED_OF_DEPTH,
        "深淵の貪欲",
        "ゴール報酬 ×3。より深い層で報酬が出やすくなる。",
        "爆弾が深層に集まり、表層が静まり返る。",
        "危険を飲み込みつつ、大報酬を狙う設計者向け。",
    ),
    Contract(
        ContractName.ECHO_OF_SILENCE,
        "静寂の残響",
        "レーダー誤差 −50%。モグラの感覚が研ぎ澄まされる。",
        "HP減衰速度が 2 倍。静寂は生命力を奪う。",
        "情報精度と生命力をトレードする契約。",
    ),
    Contract(
        ContractName.BLIND_PROPHET,
        "盲目の預言者",
        "ヒント無しでも ε-greedy を自動最適化。",
        "ヒントUIは非表示。直感だけが頼り。",
        "“視えざる設計者”としての直感力が問われる。",
    ),
    Contract(
        ContractName.ENTROPY_PACT,
        "エントロピーとの盟約",
        "偽ゴール罰が軽減され、生還率が上昇。",
        "Φ(s) の正報酬効果が無効化され、学習が鈍る。",
        "安全志向だが、長期学習では停滞を招く。",
    ),
]


@dataclass
class ScenarioConfig:
    trap_prob: float = BASE_TRAP_PROB
    deep_bias: float = 0.0
    surface_bias: float = 0.0
    goal_reward_multiplier: float = 1.0
    fake_reward_penalty: float = 1.0
    radar_noise_scale: float = 1.0
    hp_decay_multiplier: float = 1.0
    hint_visibility: bool = True
    greedy_bias: float = 0.0
    phi_reward_enabled: bool = True


class InterventionChoice(Enum):
    RETURN = ("帰還指示", -0.05, "HPを温存し地表へ撤退させる")
    SCAN = ("スキャン指示", 0.00, "周辺を精査しヒント信頼度を高める")
    PUSH = ("続行指示", 0.05, "リスクを負って掘削継続を命じる")

    def __init__(self, label: str, delta: float, description: str) -> None:
        self._label = label
        self._delta = delta
        self._description = description

    @property
    def label(self) -> str:
        return self._label

    @property
    def delta(self) -> float:
        return self._delta

    @property
    def description(self) -> str:
        return self._description


@dataclass
class MemoryFragment:
    title: str
    message: str


@dataclass
class Node:
    node_id: int
    depth: int
    parent: Optional["Node"]
    edge_cost: int
    is_trap: bool = False
    is_goal: bool = False
    children: List["Node"] = field(default_factory=list)
    position: Tuple[int, int] = (0, 0)
    fragment: Optional[MemoryFragment] = None

    def add_child(self, child: "Node") -> None:
        self.children.append(child)


# ============================================================
# Tree generation
# ============================================================


class TreeFactory:
    node_counter = 0

    @classmethod
    def build(cls, config: ScenarioConfig) -> Tuple[Node, Node, List[Node]]:
        cls.node_counter = 0
        root = cls._new_node(depth=0, parent=None, edge_cost=0)
        root.fragment = MemoryFragment("始まりのアルゴリズム", "私は報酬のために動いた。だが報酬とは何だ？")
        leaves: List[Node] = []

        def grow(node: Node) -> None:
            if node.depth >= TREE_DEPTH:
                leaves.append(node)
                return
            branch_min, branch_max = BRANCH_RANGE
            branching = random.randint(branch_min, branch_max)
            for _ in range(branching):
                cost = random.randint(1, 9)
                child = cls._new_node(node.depth + 1, node, cost)
                bias = config.deep_bias if child.depth >= TREE_DEPTH - 2 else config.surface_bias
                trap_roll = config.trap_prob + bias
                if random.random() < trap_roll:
                    child.is_trap = True
                node.add_child(child)
                if not child.is_trap:
                    grow(child)
                else:
                    child.fragment = MemoryFragment("過学習の墓場", "完璧な設計は、学習を殺す。")
            if not node.children:
                leaves.append(node)

        grow(root)

        valid = [leaf for leaf in leaves if not leaf.is_trap]
        goal = random.choice(valid) if valid else root
        goal.is_goal = True
        goal.fragment = MemoryFragment("分布の裏切り", "世界が私を試している。設計者よ、お前も同じだ。")
        all_nodes = list(iterate_nodes(root))
        compute_positions(all_nodes)
        return root, goal, all_nodes

    @classmethod
    def _new_node(cls, depth: int, parent: Optional[Node], edge_cost: int) -> Node:
        node = Node(cls.node_counter, depth, parent, edge_cost)
        cls.node_counter += 1
        return node


def iterate_nodes(root: Node) -> Iterable[Node]:
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.children))


def compute_positions(nodes: Iterable[Node]) -> None:
    layers: Dict[int, List[Node]] = {}
    for node in nodes:
        layers.setdefault(node.depth, []).append(node)
    for depth, layer_nodes in layers.items():
        layer_nodes.sort(key=lambda n: n.node_id)
        count = len(layer_nodes)
        if count == 0:
            continue
        for index, node in enumerate(layer_nodes):
            if count == 1:
                x = WIDTH // 2
            else:
                margin = 140
                x = margin + (WIDTH - margin * 2) * index // (count - 1)
            y = 120 + depth * 110
            node.position = (x, y)


# ============================================================
# Search Engine
# ============================================================


class Frontier:
    def __init__(self, algorithm: Algorithm):
        self.algorithm = algorithm
        self.container: List[Node] = []

    def push(self, node: Node, priority: float) -> None:
        self.container.append(node)
        if self.algorithm in (Algorithm.BFS, Algorithm.ASTAR, Algorithm.GREEDY):
            self.container.sort(key=lambda n: getattr(n, "_priority", 0.0))

    def pop(self) -> Node:
        if self.algorithm == Algorithm.DFS:
            return self.container.pop()
        else:
            return self.container.pop(0)

    def __len__(self) -> int:
        return len(self.container)

    def __iter__(self):
        return iter(self.container)


class MoleEngine:
    def __init__(self, root: Node, goal: Node, algorithm: Algorithm, config: ScenarioConfig):
        self.root = root
        self.goal = goal
        self.algorithm = algorithm
        self.config = config
        self.frontier = Frontier(algorithm)
        self.current: Optional[Node] = None
        self.closed: Dict[int, Node] = {}
        self.parents: Dict[int, Optional[int]] = {root.node_id: None}
        self.g_scores: Dict[int, float] = {root.node_id: 0.0}
        self.hint_bias = 0.0
        self.bias_override = False
        self.finished = False
        self.success = False
        self.path: List[Node] = []
        self.push(root, 0.0)

    def push(self, node: Node, priority: float) -> None:
        node._priority = priority  # type: ignore[attr-defined]
        self.frontier.push(node, priority)

    def heuristic(self, node: Node) -> float:
        (x1, y1), (x2, y2) = node.position, self.goal.position
        dist = math.dist((x1, y1), (x2, y2)) / 100.0
        noise = random.uniform(-1.0, 1.0) * self.config.radar_noise_scale
        if self.bias_override:
            noise *= 0.35
        return max(0.0, dist + noise)

    def step(self) -> None:
        if self.finished or len(self.frontier) == 0:
            self.finished = True
            self.success = False
            return
        node = self.frontier.pop()
        self.current = node
        self.closed[node.node_id] = node
        if node.is_goal:
            self.finished = True
            self.success = True
            self.path = self.reconstruct(node)
            return
        for child in node.children:
            if child.node_id in self.closed or child.is_trap:
                continue
            tentative_g = self.g_scores[node.node_id] + child.edge_cost
            prev_g = self.g_scores.get(child.node_id, float("inf"))
            better = tentative_g < prev_g
            if better or child not in self.frontier:
                self.parents[child.node_id] = node.node_id
                self.g_scores[child.node_id] = tentative_g
                score = self.priority(child)
                self.push(child, score)

    def priority(self, node: Node) -> float:
        g = self.g_scores.get(node.node_id, math.inf)
        h = self.heuristic(node)
        if self.algorithm == Algorithm.BFS:
            return len(self.parents)
        if self.algorithm == Algorithm.DFS:
            return -node.depth
        if self.algorithm == Algorithm.GREEDY:
            greed = max(0.05, 1.0 - self.config.greedy_bias)
            return h * greed
        return g + h

    def reconstruct(self, node: Node) -> List[Node]:
        trail: List[Node] = [node]
        while True:
            parent_id = self.parents.get(trail[-1].node_id)
            if parent_id is None:
                break
            parent_node = self.closed.get(parent_id)
            if parent_node is None:
                parent_node = next(n for n in iterate_nodes(self.root) if n.node_id == parent_id)
            trail.append(parent_node)
        return list(reversed(trail))

    def intervene(self) -> None:
        """介入: ヒューリスティックノイズを抑え、優先度を更新する。"""
        self.bias_override = True
        for node in list(self.frontier):
            priority = self.priority(node)
            node._priority = priority  # type: ignore[attr-defined]
        self.frontier.container.sort(key=lambda n: getattr(n, "_priority", 0.0))


# ============================================================
# Game State
# ============================================================


@dataclass
class MoleState:
    hp: float = 100.0
    interventions_left: int = 1
    memory_log: List[MemoryFragment] = field(default_factory=list)
    persona_line: Optional[str] = None
    last_intervention: Optional[InterventionChoice] = None
    last_delta: float = 0.0


class MolePolicyGame:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("MOLE POLICY: Echoes of the Deep")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.SysFont("meiryo", 32)
        self.font_medium = pygame.font.SysFont("meiryo", 24)
        self.font_small = pygame.font.SysFont("meiryo", 18)

        self.phase: Phase = Phase.DESIGN
        self.selected_algo: Algorithm = Algorithm.ASTAR
        self.selected_contract: Contract = CONTRACTS[0]
        self.config = ScenarioConfig()

        self.root: Optional[Node] = None
        self.goal: Optional[Node] = None
        self.nodes: List[Node] = []
        self.engine: Optional[MoleEngine] = None
        self.state = MoleState()
        self.tick_counter = 0
        self.contract_index = 0

        random.seed()

    # --------------------------------------------------------
    # Update loop
    # --------------------------------------------------------
    def run(self) -> None:
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    else:
                        self.handle_key(event.key)

            self.update(dt)
            self.draw()
        pygame.quit()

    # --------------------------------------------------------
    def handle_key(self, key: int) -> None:
        if self.phase == Phase.DESIGN:
            if key in (pygame.K_1, pygame.K_KP1):
                self.selected_algo = Algorithm.BFS
            elif key in (pygame.K_2, pygame.K_KP2):
                self.selected_algo = Algorithm.DFS
            elif key in (pygame.K_3, pygame.K_KP3):
                self.selected_algo = Algorithm.GREEDY
            elif key in (pygame.K_4, pygame.K_KP4):
                self.selected_algo = Algorithm.ASTAR
            elif key in (pygame.K_q, pygame.K_LEFT):
                self.contract_index = (self.contract_index - 1) % len(CONTRACTS)
                self.selected_contract = CONTRACTS[self.contract_index]
            elif key in (pygame.K_e, pygame.K_RIGHT):
                self.contract_index = (self.contract_index + 1) % len(CONTRACTS)
                self.selected_contract = CONTRACTS[self.contract_index]
            elif key == pygame.K_SPACE:
                self.start_observation()
        elif self.phase == Phase.OBSERVE:
            if key == pygame.K_SPACE:
                # 設計者は無力さを噛み締めるのみ。スペースで介入要件をチェック。
                if self.state.hp <= 30 and self.state.interventions_left > 0:
                    self.phase = Phase.INTERVENE
                    persona = PERSONAS[self.selected_algo]
                    self.state.persona_line = persona.quotes["intervene"]
        elif self.phase == Phase.INTERVENE:
            if key == pygame.K_RETURN:
                if self.engine:
                    self.engine.intervene()
                self.state.interventions_left -= 1
                self.phase = Phase.OBSERVE
            elif key == pygame.K_BACKSPACE:
                self.phase = Phase.OBSERVE
        elif self.phase == Phase.RESOLVE:
            if key == pygame.K_SPACE:
                self.phase = Phase.DESIGN

    # --------------------------------------------------------
    def start_observation(self) -> None:
        self.config = ScenarioConfig()
        self.selected_contract.apply_to(self.config)
        self.root, self.goal, self.nodes = TreeFactory.build(self.config)
        if self.goal and self.goal.fragment:
            self.state.memory_log = [self.goal.fragment]
        else:
            self.state.memory_log = []
        persona = PERSONAS[self.selected_algo]
        self.state.persona_line = persona.quotes["start"]
        self.engine = MoleEngine(self.root, self.goal, self.selected_algo, self.config)
        self.state.hp = 100.0
        self.state.interventions_left = 1
        self.phase = Phase.OBSERVE
        self.tick_counter = 0

    # --------------------------------------------------------
    def update(self, dt: float) -> None:
        if self.phase != Phase.OBSERVE or not self.engine:
            return
        self.tick_counter += 1
        decay = 0.7 * self.config.hp_decay_multiplier
        if self.engine.current and self.engine.current.is_trap:
            decay += 4.0
        self.state.hp = max(0.0, self.state.hp - decay * dt * FPS / 60.0)

        if self.tick_counter % 6 == 0:
            self.engine.step()

        if self.engine.finished:
            persona = PERSONAS[self.selected_algo]
            if self.engine.success:
                self.state.persona_line = persona.quotes["success"]
            else:
                self.state.persona_line = persona.quotes["failure"]
            self.phase = Phase.RESOLVE
            return

        if self.state.hp <= 0:
            self.engine.finished = True
            self.engine.success = False
            self.phase = Phase.RESOLVE

    # --------------------------------------------------------
    def draw(self) -> None:
        self.screen.fill(BG_COLOR)
        if self.phase == Phase.DESIGN:
            self.draw_design()
        else:
            if self.root and self.nodes:
                self.draw_tree()
            self.draw_hud()
            if self.phase == Phase.INTERVENE:
                self.draw_intervene_overlay()
            if self.phase == Phase.RESOLVE:
                self.draw_result_overlay()
        pygame.display.flip()

    # --------------------------------------------------------
    def draw_design(self) -> None:
        title = self.font_large.render("MOLE POLICY: Echoes of the Deep", True, TEXT_COLOR)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 60))

        subtitle = self.font_medium.render("設計フェーズ: 方策と契約を選択してください", True, TEXT_COLOR)
        self.screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 120))

        persona_section = self.font_medium.render("方策人格 (1-4)", True, TEXT_COLOR)
        self.screen.blit(persona_section, (140, 220))
        for idx, algo in enumerate(Algorithm, start=1):
            persona = PERSONAS[algo]
            text = f"{idx}. {persona.title} / {algo.name}"
            color = TEXT_COLOR if algo != self.selected_algo else (255, 220, 120)
            line = self.font_medium.render(text, True, color)
            self.screen.blit(line, (180, 220 + idx * 42))
            desc = self.font_small.render(persona.description, True, color)
            self.screen.blit(desc, (220, 220 + idx * 42 + 28))

        contract_title = self.font_medium.render("契約 (←/→)", True, TEXT_COLOR)
        self.screen.blit(contract_title, (900, 220))
        contract = self.selected_contract
        contract_name = self.font_medium.render(f"{contract.title}", True, (255, 220, 150))
        self.screen.blit(contract_name, (900, 270))
        contract_gain = self.font_small.render(f"恩恵: {contract.gain_text}", True, TEXT_COLOR)
        self.screen.blit(contract_gain, (900, 310))
        contract_cost = self.font_small.render(f"代償: {contract.cost_text}", True, TEXT_COLOR)
        self.screen.blit(contract_cost, (900, 340))
        contract_desc = self.font_small.render(contract.description, True, TEXT_COLOR)
        self.screen.blit(contract_desc, (900, 380))

        start_msg = self.font_medium.render("SPACE: 観察フェーズへ", True, (255, 220, 120))
        self.screen.blit(start_msg, (WIDTH // 2 - start_msg.get_width() // 2, HEIGHT - 160))

    # --------------------------------------------------------
    def draw_tree(self) -> None:
        if not self.nodes or not self.engine:
            return
        for node in self.nodes:
            for child in node.children:
                color = EDGE_VISITED_COLOR if child.node_id in self.engine.closed else EDGE_COLOR
                width = 4 + child.edge_cost // 2
                pygame.draw.line(self.screen, color, node.position, child.position, width)
                self.draw_edge_cost(node.position, child.position, child.edge_cost)

        for node in self.nodes:
            x, y = node.position
            radius = 18
            color = NODE_COLOR
            if node.is_goal:
                color = GOAL_COLOR
            elif node.is_trap:
                color = TRAP_COLOR
            elif self.engine and node.node_id in self.engine.closed:
                color = CLOSED_COLOR
            pygame.draw.circle(self.screen, color, (x, y), radius)
            pygame.draw.circle(self.screen, (30, 30, 40), (x, y), radius, 2)
            label = self.font_small.render(str(node.node_id), True, BG_COLOR)
            self.screen.blit(label, label.get_rect(center=(x, y)))

        if self.engine and self.engine.current:
            cx, cy = self.engine.current.position
            pygame.draw.circle(self.screen, CURRENT_COLOR, (cx, cy), 26, 2)

        if self.engine and self.engine.path:
            for a, b in zip(self.engine.path, self.engine.path[1:]):
                pygame.draw.line(self.screen, PATH_COLOR, a.position, b.position, 6)

    # --------------------------------------------------------
    def draw_edge_cost(self, start: Tuple[int, int], end: Tuple[int, int], cost: int) -> None:
        mx = (start[0] + end[0]) // 2
        my = (start[1] + end[1]) // 2
        surf = self.font_small.render(str(cost), True, TEXT_COLOR)
        rect = surf.get_rect(center=(mx, my - 12))
        pygame.draw.rect(self.screen, PANEL_COLOR, rect.inflate(6, 4))
        self.screen.blit(surf, rect)

    # --------------------------------------------------------
    def draw_hud(self) -> None:
        panel_rect = pygame.Rect(0, HEIGHT - 220, WIDTH, 220)
        pygame.draw.rect(self.screen, PANEL_COLOR, panel_rect)
        pygame.draw.line(self.screen, (35, 35, 45), (0, HEIGHT - 220), (WIDTH, HEIGHT - 220), 2)

        if not self.engine or not self.goal:
            return
        persona = PERSONAS[self.selected_algo]

        algo_text = self.font_medium.render(f"アルゴリズム人格: {persona.title}", True, TEXT_COLOR)
        self.screen.blit(algo_text, (40, HEIGHT - 210))
        quote = self.state.persona_line or ""
        quote_surface = self.font_small.render(quote, True, (200, 200, 220))
        self.screen.blit(quote_surface, (40, HEIGHT - 170))

        hp_bar_width = 320
        hp_ratio = self.state.hp / 100.0
        hp_rect = pygame.Rect(40, HEIGHT - 140, hp_bar_width, 18)
        pygame.draw.rect(self.screen, (80, 40, 40), hp_rect)
        pygame.draw.rect(self.screen, (220, 80, 80), (40, HEIGHT - 140, hp_bar_width * hp_ratio, 18))
        hp_label = self.font_small.render(f"生命力: {self.state.hp:05.1f}", True, TEXT_COLOR)
        self.screen.blit(hp_label, (40, HEIGHT - 165))

        stats_x = 420
        lines = []
        lines.append(f"フロンティア: {len(self.engine.frontier.container)}  探索済み: {len(self.engine.closed)}")
        score = self.engine.g_scores.get(self.goal.node_id) if self.engine.success else None
        score_text = f"{score:.0f}" if score is not None else "未到達"
        lines.append(f"スコア（累積コスト）: {score_text}")
        status_text = "はい" if self.engine.success else "進行中"
        lines.append(f"ゴール達成: {status_text}")
        if len(self.engine.frontier.container) > 0:
            g_vals = [self.engine.g_scores.get(n.node_id, 0.0) for n in self.engine.frontier.container]
            h_vals = [self.engine.heuristic(n) for n in self.engine.frontier.container]
            f_vals = [g + h for g, h in zip(g_vals, h_vals)]
            lines.append(
                "平均/最大 g:{:.1f}/{:.1f}  h:{:.1f}/{:.1f}  f:{:.1f}/{:.1f}".format(
                    sum(g_vals) / len(g_vals), max(g_vals),
                    sum(h_vals) / len(h_vals), max(h_vals),
                    sum(f_vals) / len(f_vals), max(f_vals),
                )
            )
        else:
            lines.append("平均/最大 g/h/f: －")
        lines.append(f"介入残数: {self.state.interventions_left}")

        y = HEIGHT - 210
        for text in lines:
            surface = self.font_small.render(text, True, TEXT_COLOR)
            self.screen.blit(surface, (stats_x, y))
            y += 28

        contract_info = self.font_small.render(
            f"契約: {self.selected_contract.title}（恩恵: {self.selected_contract.gain_text} / 代償: {self.selected_contract.cost_text}）",
            True,
            (210, 210, 230),
        )
        self.screen.blit(contract_info, (40, HEIGHT - 90))

        help_text = "観察: SPACE=介入判定  /  介入フェーズ: ENTER=確定  BACKSPACE=中断"
        help_surface = self.font_small.render(help_text, True, (200, 200, 200))
        self.screen.blit(help_surface, (40, HEIGHT - 60))

    # --------------------------------------------------------
    def draw_intervene_overlay(self) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 20, 30, 160))
        self.screen.blit(overlay, (0, 0))

        title = self.font_large.render("介入フェーズ", True, (255, 220, 120))
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 120))

        msg = [
            "設計者よ、モグラに直接指令を送ることができる。",
            "ENTER: 介入してヒューリスティックノイズを抑える",
            "BACKSPACE: 何もせず観察に戻る",
            "（介入は1ラウンド1回のみ。失敗すれば次の覚醒が歪む）",
        ]
        for i, line in enumerate(msg):
            surface = self.font_medium.render(line, True, TEXT_COLOR)
            self.screen.blit(surface, (WIDTH // 2 - surface.get_width() // 2, HEIGHT // 2 - 40 + i * 40))

    # --------------------------------------------------------
    def draw_result_overlay(self) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 210))
        self.screen.blit(overlay, (0, 0))

        status = "成功" if self.engine and self.engine.success else "失敗"
        status_color = GOAL_COLOR if status == "成功" else TRAP_COLOR
        title = self.font_large.render(f"掘削結果: {status}", True, status_color)
        self.screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 160))

        persona = PERSONAS[self.selected_algo]
        reflection = persona.quotes["success"] if status == "成功" else persona.quotes["failure"]
        reflection_surface = self.font_medium.render(reflection, True, (220, 220, 240))
        self.screen.blit(reflection_surface, (WIDTH // 2 - reflection_surface.get_width() // 2, HEIGHT // 2 - 80))

        if self.state.memory_log:
            fragment = self.state.memory_log[-1]
            frag_title = self.font_medium.render(f"記憶: {fragment.title}", True, (200, 200, 255))
            frag_body = self.font_small.render(fragment.message, True, (200, 200, 220))
            self.screen.blit(frag_title, (WIDTH // 2 - frag_title.get_width() // 2, HEIGHT // 2))
            self.screen.blit(frag_body, (WIDTH // 2 - frag_body.get_width() // 2, HEIGHT // 2 + 40))

        prompt = self.font_medium.render("SPACE: 再設計フェーズへ", True, TEXT_COLOR)
        self.screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, HEIGHT // 2 + 140))


# ============================================================
# Entry point
# ============================================================


def main() -> None:
    try:
        game = MolePolicyGame()
        game.run()
    except Exception as exc:  # pragma: no cover - runtime guard
        print("致命的なエラーが発生しました:", exc)
        pygame.quit()
        sys.exit(1)


if __name__ == "__main__":
    main()
