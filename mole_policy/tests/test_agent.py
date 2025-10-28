from agent import QAgent

def test_agent_q_update():
    agent = QAgent({"alpha": 0.5, "gamma": 0.9})
    s = {"depth": 1, "hp": 100}
    a = "dig"
    r = 10
    s_next = {"depth": 2, "hp": 90}
    agent.observe(s, a, r, s_next, False)
    key = agent._state_key(s)
    assert (key, a) in agent.q_table
