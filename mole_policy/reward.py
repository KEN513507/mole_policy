# reward.py
# 報酬成形関数

def potential(state) -> float:
    # 状態のdepthを潜在的価値Φとして扱う
    if isinstance(state, dict):
        return state.get("depth", 0) * 0.1
    elif isinstance(state, tuple):
        return state[0] * 0.1
    return 0.0

def shaped_reward(r: float, phi_s: float, phi_s_next: float, gamma: float) -> float:
    return r + gamma * phi_s_next - phi_s
