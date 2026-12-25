"""Billy Goes Bowling: recompiler checks and scripted runs of the real game, without a window."""
import os
import unittest

from centris.testing import Harness, M68kRecompilerChecks, crop, pixel_at

H = Harness(__file__)


class RecompilerTest(M68kRecompilerChecks, unittest.TestCase):
    """The recompiler's reading of the original 68000 code."""

    H = H
    MIN_INSTRUCTIONS = 10000  # it is a small program


class GameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.build()

    def play(self, name, lines, data_dir=None):
        """Run the script lines in a fresh data folder and check that the game ends normally."""
        data = data_dir or H.fresh_dir(name + "_data")
        r = H.run_script(name + ".script", [*lines, "quit"], data_dir=data, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        return data

    def test_first_level(self):
        """Play "Easy Land One" from the map to its exit, then walk on to the next land.

        The game only lets Billy walk on from a land he has defeated, so the same walk after giving
        up the level with Escape is the counter-example."""
        with open(os.path.join(H.scripts, "easy_land_one.txt"), encoding="ascii") as f:
            level = f.read().split()
        level = [" ".join(level[i:i + 2]) for i in range(0, len(level), 2)]
        enter = ["wait 300", "key return", "wait 200", "click 471 262", "wait 120",
                 "click 64 65", "wait 120", "click 64 65", "wait 90", "key space", "wait 60"]
        walk_on = ["wait 400", "click 160 61", "wait 200"]
        won, lost = H.out("level_won.bmp"), H.out("level_lost.bmp")
        self.play("level_won", [*enter, *level, *walk_on, f"screenshot {won}"])
        self.play("level_lost", [*enter, "key escape", *walk_on, f"screenshot {lost}"])
        unplayed = pixel_at(won, 40, 226)
        self.assertEqual(pixel_at(won, 64, 65), 0x808080, "a defeated land is grey")
        self.assertNotEqual(pixel_at(won, 160, 61), unplayed, "Billy did not walk on")
        self.assertEqual(pixel_at(lost, 160, 61), unplayed)

    def test_controls_keep_their_keys(self):
        """Opening the Controls dialog and pressing Okay leaves D walking to the right."""
        start = ["wait 300", "key return", "wait 200"]
        play = ["click 471 262", "wait 120", "click 64 65", "wait 120", "click 64 65", "wait 90", "key space", "wait 60"]
        shots = [H.out(f"controls_{n}.bmp") for n in ("plain", "okay", "idle")]
        self.play("controls_plain", [*start, *play, "key d", "wait 40", f"screenshot {shots[0]}"])
        self.play("controls_okay", [*start, "click 398 319", "wait 120", "key return", "wait 120", *play,
                                    "key d", "wait 40", f"screenshot {shots[1]}"])
        self.play("controls_idle", [*start, *play, "wait 40", f"screenshot {shots[2]}"])
        # Billy starts at the left edge; past x = 100 there is only something new if he has walked
        plain, okay, idle = (self.billy(s) for s in shots)
        self.assertGreater(plain, idle + 10)
        self.assertGreater(okay, idle + 10)

    def billy(self, shot):
        """The horizontal position of Billy's blue trousers in the first zone."""
        width = 200
        px = crop(shot, 0, 240, width, 310)
        xs = [i // 3 % width for i in range(0, len(px), 3) if px[i] > 140 and px[i + 1] < 40 and px[i + 2] < 40]
        self.assertTrue(xs, "Billy is not in the picture")
        return sum(xs) // len(xs)


if __name__ == "__main__":
    unittest.main()
