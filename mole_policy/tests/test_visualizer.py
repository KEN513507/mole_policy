import pygame
from env import MoleEnv
from visualizer import Visualizer

def test_visualizer_initializes_correctly():
    pygame.init()
    cfg = {"max_depth": 2, "branching_factor": 2, "width": 640, "height": 480}
    env = MoleEnv(cfg)
    surface = pygame.Surface((cfg["width"], cfg["height"]))
    viz = Visualizer(cfg, surface)
    assert viz.surface is not None
    assert isinstance(viz.surface, pygame.Surface)
    pygame.quit()