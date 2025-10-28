from env import MoleEnv
from agent import QAgent

def test_env_agent_integration():
    env = MoleEnv({"max_depth": 2, "contract_name": "cautious"})
    agent = QAgent({})
    s = env.reset()
    actions = env.available_actions(s)
    a = agent.act(s, actions)
    s_next, r, done, info = env.step(a)
    agent.observe(s, a, r, s_next, done)
    assert isinstance(s_next, dict)
