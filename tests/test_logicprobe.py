import unittest
from logicprobe.main import load_state_machine

class TestLogicProbe(unittest.TestCase):
    def test_load_state_machine_invalid_file(self):
        sm = load_state_machine("does_not_exist.json")
        self.assertIsNone(sm)

if __name__ == '__main__':
    unittest.main()
