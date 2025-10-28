#C:\Users\user\Documents\Projects\Knowledge_Representation\mole_policy\tests\test_visualizer_camera.py
#ウィンドウのカメラの挙動Test
import pygame

from env import MoleEnv
from visualizer import Visualizer

def test_camera_follows_mole_center():
    pygame.init()

    cfg = {
        "max_depth": 5,
        "branching_factor": 3,
        "width": 800,
        "height": 600,
        "world_width": 4000,
        "world_height": 3000,
    }

    env = MoleEnv(cfg)
    window_surface = pygame.Surface((cfg["width"], cfg["height"]))
    viz = Visualizer(cfg, window_surface)

    # world_surface が正しいサイズで生成されているか
    assert hasattr(viz, "world_surface")
    assert viz.world_surface.get_size() == (cfg["world_width"], cfg["world_height"])

    # テスト対象: カメラオフセットの計算
    def check_camera_position(node_x, node_y):
        viz.camera_x, viz.camera_y = viz._calc_camera(node_x, node_y)
        # 中央に近い範囲にモグラが描画される（中心±50px以内）
        mole_screen_x = node_x - viz.camera_x
        mole_screen_y = node_y - viz.camera_y
        assert abs(mole_screen_x - cfg["width"] / 2) < 50
        assert abs(mole_screen_y - cfg["height"] / 2) < 50

    # 仮想的な木ノード座標でチェック
    check_camera_position(100, 100)        # 左上端
    check_camera_position(2000, 1500)      # 中央付近
    check_camera_position(3900, 2900)      # 右下端

    pygame.quit()
