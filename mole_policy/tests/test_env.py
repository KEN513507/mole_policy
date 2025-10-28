from env import MoleEnv

class TestMoleEnv:
    def test_env_reset(self):
        env = MoleEnv({"max_depth": 3, "gamma": 0.9, "contract_name": "cautious"})
        s = env.reset()
        assert s["hp"] == 100