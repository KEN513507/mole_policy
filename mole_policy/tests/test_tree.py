import pytest
from env import MoleEnv, TreeNode

@pytest.fixture
def sample_env():
    cfg = {"max_depth": 3, "branching_factor": 3, "contract_name": "cautious"}
    return MoleEnv(cfg)

def test_tree_structure_depth(sample_env):
    """全ノードの深さが max_depth 以下である"""
    nodes = []

    def traverse(node):
        nodes.append(node)
        for c in node.children:
            traverse(c)

    traverse(sample_env.tree)

    assert all(0 <= n.depth <= sample_env.max_depth for n in nodes)
    assert sample_env.tree.depth == 0  # root check

def test_tree_branching(sample_env):
    """各ノードの子数が branching_factor 以下"""
    bf = sample_env.cfg.get("branching_factor", 3)

    def traverse(node):
        assert len(node.children) <= bf
        for c in node.children:
            traverse(c)

    traverse(sample_env.tree)

def test_goal_node_exists(sample_env):
    """ゴールノードが最低1つ存在する"""
    def traverse(node):
        if node.is_goal:
            return True
        return any(traverse(c) for c in node.children)

    assert traverse(sample_env.tree), "No goal node found in tree"

def test_parent_child_consistency(sample_env):
    """親子関係が孤立していない"""
    def traverse(node):
        for c in node.children:
            assert isinstance(c, TreeNode)
            assert c.depth == node.depth + 1
            traverse(c)

    traverse(sample_env.tree)

def test_bomb_nodes_valid(sample_env):
    """爆弾ノードがゴール階層より浅い位置にのみ存在"""
    bomb_nodes = []

    def traverse(node):
        if node.is_bomb:
            bomb_nodes.append(node)
        for c in node.children:
            traverse(c)

    traverse(sample_env.tree)
    assert all(n.depth < sample_env.max_depth for n in bomb_nodes)
