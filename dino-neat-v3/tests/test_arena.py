import unittest
from arena import Arena,Obstacle
from brain import inputs,action

class Physics(unittest.TestCase):
    def test_seed(self):
        a,b=Arena(range(100),42),Arena(range(100),42)
        for _ in range(50):
            a.step({i:0 for i in range(100)}); b.step({i:0 for i in range(100)})
        self.assertEqual(a.snapshot(),b.snapshot())
    def test_duck(self):
        a=Arena([1,2],42)
        a.obstacles=[Obstacle(45,40,24,79,"flyer")]; a.next_x=10000
        for _ in range(6): a.step({1:0,2:2})
        self.assertFalse(a.agents[1].alive)
        self.assertTrue(a.agents[2].alive)
        self.assertEqual(a.agents[1].cause,"flyer")
    def test_jump(self):
        a=Arena([1,2],42)
        a.obstacles=[Obstacle(125,26,36,104,"rock")]; a.next_x=10000
        for i in range(11): a.step({1:0,2:1 if i==0 else 0})
        self.assertFalse(a.agents[1].alive)
        self.assertTrue(a.agents[2].alive)
        for _ in range(15): a.step({1:0,2:0})
        self.assertEqual(a.agents[2].y,93)
    def test_agents_independent(self):
        a=Arena(range(100),42)
        a.step({i:i%3 for i in range(100)})
        self.assertEqual(a.alive(),100)
        self.assertEqual(a.agents[0].y,93)
        self.assertLess(a.agents[1].y,93)
        self.assertTrue(a.agents[2].duck)
        self.assertEqual(len(inputs(a.state(a.agents[0]))),7)
    def test_three_actions(self):
        class Net:
            def activate(self,_): return [0.1,0.2,0.9]
        a=Arena([1],42)
        self.assertEqual(action(Net(),a.state(a.agents[1])),2)

if __name__=="__main__":unittest.main()
