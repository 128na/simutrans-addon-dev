"""描画の枠（render_slots.py）の待ち取り（acquire_wait。#604）。Blender は使わない。"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import render_slots  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def clock(self):
        return self.now

    def sleep(self, sec):
        self.now += sec


class AcquireWaitTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pool = render_slots.SlotPool(tmp.name, 2)

    def test_takes_a_free_slot_at_once(self):
        slot = render_slots.acquire_wait(self.pool, timeout=1)
        self.addCleanup(slot.release)
        self.assertIsNotNone(slot)

    def test_times_out_when_all_slots_are_held_and_reports(self):
        held = [self.pool.try_acquire(), self.pool.try_acquire()]
        self.addCleanup(lambda: [s.release() for s in held])
        fake = FakeClock()
        reports = []
        got = render_slots.acquire_wait(self.pool, timeout=100, interval=2, report=lambda sec, total: reports.append((sec, total)),
                                        report_every=30, sleep=fake.sleep, clock=fake.clock)
        self.assertIsNone(got)
        self.assertEqual(reports[0], (0, 2))  # 最初に空きが無かったときにすぐ出す
        self.assertEqual([r[0] for r in reports], [0, 30, 60, 90])

    def test_takes_the_slot_when_one_is_released_while_waiting(self):
        held = [self.pool.try_acquire(), self.pool.try_acquire()]
        fake = FakeClock()

        def sleep(sec):
            fake.sleep(sec)
            if fake.now >= 10 and held:
                held.pop().release()

        slot = render_slots.acquire_wait(self.pool, timeout=100, interval=2, sleep=sleep, clock=fake.clock)
        self.addCleanup(slot.release)
        self.addCleanup(lambda: [s.release() for s in held])
        self.assertIsNotNone(slot)
        self.assertGreaterEqual(fake.now, 10)


if __name__ == "__main__":
    unittest.main()
