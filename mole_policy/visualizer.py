import pygame, math
from typing import Any, Dict, Optional


class Visualizer:
    def __init__(self, cfg: dict, surface: Optional["pygame.Surface"]):
        self.cfg = cfg
        self.width = cfg.get("width", 960)
        self.height = cfg.get("height", 540)
        self.world_width = cfg.get("world_width", 4000)
        self.world_height = cfg.get("world_height", 3000)

        if surface and not pygame.get_init():
            pygame.init()
        pygame.font.init()

        self.surface = surface
        self.font = pygame.font.SysFont("consolas", 20) if surface else None
        self._node_pos_cache = {}

        # world/camera設計
        self.world_surface = pygame.Surface((self.world_width, self.world_height))
        self.camera_x = 0
        self.camera_y = 0

    # ✅ 正式名称を _calc_camera に統一
    def _calc_camera(self, target_x: float, target_y: float):
        """ターゲットを常に画面中心にするカメラオフセット（world端でも中心に来る）"""
        half_w, half_h = self.width // 2, self.height // 2
        cam_x = int(target_x - half_w)
        cam_y = int(target_y - half_h)
        return cam_x, cam_y

    def update_camera(self, focus_x: float, focus_y: float):
        """フォーカス位置に基づいてカメラ位置を更新"""
        self.camera_x, self.camera_y = self._calc_camera(focus_x, focus_y)

    def draw(self, env: Any, s: Any, info: Dict[str, Any]):
        if not self.surface:
            return

        self.world_surface.fill((40, 40, 40))

        def draw_tree(node, x, y, angle, depth):
            node_radius = 16
            branch_len = 80 * (1.15 ** depth)
            n = len(node.children)
            spread = math.pi / 3
            for i, child in enumerate(node.children):
                theta = angle + (i - (n - 1) / 2) * spread
                cx = x + math.cos(theta) * branch_len
                cy = y + math.sin(theta) * branch_len
                pygame.draw.line(self.world_surface, (120, 80, 40), (x, y), (cx, cy), 2)
                draw_tree(child, cx, cy, theta, depth + 1)

            color = (200, 180, 120)
            txt_color = (255, 255, 220)
            if getattr(node, "is_goal", False):
                color = (80, 200, 80)
                txt_color = (0, 0, 0)

            pygame.draw.circle(self.world_surface, color, (int(x), int(y)), node_radius)
            pygame.draw.circle(self.world_surface, (80, 60, 40), (int(x), int(y)), node_radius, 2)
            font_size = max(12, 20 - depth * 2)
            font = pygame.font.SysFont("meiryo", font_size, bold=True)
            txt = font.render(str(node.id), True, txt_color)
            txt_rect = txt.get_rect(center=(x, y - node_radius - 10))
            self.world_surface.blit(txt, txt_rect)

        tree = getattr(env, "tree", None)
        if tree:
            draw_tree(tree, self.world_width // 2, self.world_height // 6, math.pi / 2, 0)

        def find_node_pos(node, target_id, x, y, angle):
            if node.id == target_id:
                self._node_pos_cache[node.id] = (x, y)
                return (x, y)
            if node.id in self._node_pos_cache:
                return self._node_pos_cache[node.id]
            n = len(node.children)
            branch_len = 70
            for i, child in enumerate(node.children):
                theta = angle + (i - (n - 1) / 2) * (math.pi / 6)
                cx = x + math.cos(theta) * branch_len
                cy = y + math.sin(theta) * branch_len
                res = find_node_pos(child, target_id, cx, cy, theta)
                if res:
                    self._node_pos_cache[child.id] = res
                    return res
            return None

        agent_id = s.get("node_id", tree.id if tree else None)
        agent_pos = None
        if tree and agent_id:
            agent_pos = find_node_pos(tree, agent_id, self.world_width // 2, self.world_height // 6, math.pi / 2)
            if agent_pos:
                self.update_camera(*agent_pos)
                pygame.draw.circle(self.world_surface, (0, 120, 255), (int(agent_pos[0]), int(agent_pos[1])), 12, 2)
                pygame.draw.circle(self.world_surface, (255, 255, 255), (int(agent_pos[0]), int(agent_pos[1])), 14, 2)

        # world_surface の一部を画面に blit
        self.surface.blit(
            self.world_surface,
            (0, 0),
            pygame.Rect(self.camera_x, self.camera_y, self.width, self.height),
        )

        # HPバー
        hp_ratio = max(0, s.get("hp", 100) / 100)
        pulse = math.sin((pygame.time.get_ticks() % 6000) / 300.0) * 0.1 + 1.0
        hp_width = int(200 * hp_ratio * pulse)
        hp_color = (int(255 * (1 - hp_ratio)), int(255 * hp_ratio), 50)
        pygame.draw.rect(self.surface, hp_color, (30, self.height - 40, hp_width, 16))

        if s.get("hp", 100) < 30:
            overlay = pygame.Surface(self.surface.get_size(), pygame.SRCALPHA)
            overlay.fill((255, 0, 0, 50))
            self.surface.blit(overlay, (0, 0))

        if self.font:
            text = self.font.render(
                f"Depth:{s.get('depth', 0)} HP:{s.get('hp', 0):.1f}",
                True,
                (255, 255, 255),
            )
            self.surface.blit(text, (20, 60))

        pygame.display.flip()

    def notify(self, event: str, payload: Optional[dict] = None):
        print(f"[visualizer] {event}: {payload}")
