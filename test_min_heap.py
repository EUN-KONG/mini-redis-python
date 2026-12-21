import unittest

from min_heap import MinHeap


class MinHeapTest(unittest.TestCase):
    def setUp(self):
        self.heap = MinHeap()

    def test_empty(self):
        # 빈 힙에서도 조회와 삭제가 안전해야 합니다.
        self.assertIsNone(self.heap.peek())
        self.assertIsNone(self.heap.pop())
        self.assertEqual(self.heap.size(), 0)

    def test_peek(self):
        # 조회만 하면 항목이 그대로 남습니다.
        self.heap.push((10, "사과"))
        self.assertEqual(self.heap.peek(), (10, "사과"))
        self.assertEqual(self.heap.size(), 1)
        self.assertEqual(self.heap.pop(), (10, "사과"))
        self.assertEqual(self.heap.size(), 0)

    def test_expiration_order(self):
        # 입력 순서와 관계없이 만료 시각이 빠른 순서로 나와야 합니다.
        for time in (7, 3, 5, 1, 6, 2, 4):
            self.heap.push((time, str(time)))
        for time in range(1, 8):
            self.assertEqual(self.heap.pop(), (time, str(time)))

    def test_same_time(self):
        # 만료 시각이 같은 항목과 중간에 새로 넣은 항목도 확인합니다.
        self.heap.push((5, "b"))
        self.heap.push((5, "a"))
        self.assertEqual(self.heap.pop(), (5, "a"))
        self.heap.push((1, "c"))
        self.assertEqual(self.heap.pop(), (1, "c"))
        self.assertEqual(self.heap.pop(), (5, "b"))
