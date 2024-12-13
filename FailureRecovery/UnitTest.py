import unittest
from datetime import datetime, timedelta
import time
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../')))
from StorageManager.classes import StorageEngine, DataWrite
from classes import LinkedList, Node, Block, FailureRecovery, LogEntry, ActionEnum, RecoverCriteria

class MockStorageEngine(StorageEngine):
    def __init__(self):
        super().__init__()
        self.data = {}

    def write_checkpoint(self, buffer):
        print("[MOCK] write_checkpoint called with buffer:", buffer)

    def write_block(self, data_write: DataWrite):
        print(f"[MOCK] write_block called with table: {data_write.table}, values: {data_write.new_val}")
        if data_write.table not in self.data:
            self.data[data_write.table] = []

        if data_write.condition is None:  # insert
            self.data[data_write.table].append(dict(zip(data_write.column, data_write.new_val)))
        else:  # update
            for row in self.data[data_write.table]:
                if all(row[cond.column] == cond.operand for cond in data_write.condition):
                    for col, val in zip(data_write.column, data_write.new_val):
                        row[col] = val

class TestFailureRecovery(unittest.TestCase):
    def setUp(self):
        self.storage_engine = MockStorageEngine()
        self.failure_recovery = FailureRecovery(storage_manager_engine=self.storage_engine)

    def tearDown(self):
        try:
            os.remove("log.dat")
        except FileNotFoundError:
            pass

    def test_write_log(self):
        log_entry = LogEntry(
            transaction_id=1,
            action=ActionEnum.UPDATE,
            table="test_table",
            primary_key={"id": 1},
            field="test_field",
            old_value="old_value",
            new_value="new_value",
            timestamp=datetime.now(),
        )
        self.failure_recovery.write_log(log_entry)
        self.assertEqual(len(self.failure_recovery._FailureRecovery__log_buffer), 1)
        print("[PASS] test_write_log")

    def test_recover(self):
        log_start = LogEntry(
            transaction_id=1,
            action=ActionEnum.START,
        )
        log_entry = LogEntry(
            transaction_id=1,
            action=ActionEnum.UPDATE,
            table="test_table",
            primary_key={"id": 1},
            field="test_field",
            old_value="old_value",
            new_value="new_value",
            timestamp=datetime.now(),
        )
        self.failure_recovery.write_log(log_start)

        self.failure_recovery.write_log(log_entry)
        criteria = RecoverCriteria(transaction_id=1)
        self.failure_recovery.recover(criteria)
        print("[PASS] test_recover")

    def test_save_checkpoint(self):
        self.failure_recovery._FailureRecovery__save_checkpoint()
        print("[PASS] test_save_checkpoint")

    def test_recover_system(self):
        log_entry_1 = LogEntry(
            transaction_id=1,
            action=ActionEnum.UPDATE,
            table="test_table",
            primary_key={"id": 1},
            field="test_field",
            old_value="old_value",
            new_value="new_value",
            timestamp=datetime.now(),
        )
        log_entry_2 = LogEntry(
            transaction_id=2,
            action=ActionEnum.UPDATE,
            table="test_table",
            primary_key={"id": 2},
            field="test_field",
            old_value="old_value2",
            new_value="new_value2",
            timestamp=datetime.now(),
        )
        self.failure_recovery.write_log(log_entry_1)
        self.failure_recovery.write_log(log_entry_2)

        self.failure_recovery.recover_system()
        print("[PASS] test_recover_system")

class TestLRUBuffer(unittest.TestCase):
    def setUp(self):
        self.max_size = 3
        self.buffer = LinkedList(max_size=self.max_size)

    def test_insert_first(self):
        node1 = Node("A")
        self.buffer.insert_first(node1)
        self.assertEqual(self.buffer.head, node1)
        self.assertEqual(self.buffer.tail, node1)
        self.assertEqual(self.buffer.size, 1)
        print("[PASS] test_insert_first")

    def test_insert_last(self):
        node1 = Node("A")
        node2 = Node("B")
        self.buffer.insert_last(node1)
        self.buffer.insert_last(node2)
        self.assertEqual(self.buffer.head, node1)
        self.assertEqual(self.buffer.tail, node2)
        self.assertEqual(self.buffer.size, 2)
        print("[PASS] test_insert_last")

    def test_remove(self):
        node1 = Node("A")
        node2 = Node("B")
        self.buffer.insert_last(node1)
        self.buffer.insert_last(node2)

        removed = self.buffer.remove("A")
        self.assertEqual(removed, node1)
        self.assertEqual(self.buffer.head, node2)
        self.assertEqual(self.buffer.size, 1)

        removed = self.buffer.remove("B")
        self.assertEqual(removed, node2)
        self.assertEqual(self.buffer.head, None)
        self.assertEqual(self.buffer.tail, None)
        self.assertEqual(self.buffer.size, 0)
        print("[PASS] test_remove")

    def test_pop_front(self):
        node1 = Node("A")
        node2 = Node("B")
        self.buffer.insert_last(node1)
        self.buffer.insert_last(node2)

        popped = self.buffer.pop_front()
        self.assertEqual(popped, node1)
        self.assertEqual(self.buffer.head, node2)
        self.assertEqual(self.buffer.size, 1)

        popped = self.buffer.pop_front()
        self.assertEqual(popped, node2)
        self.assertEqual(self.buffer.head, None)
        self.assertEqual(self.buffer.tail, None)
        self.assertEqual(self.buffer.size, 0)
        print("[PASS] test_pop_front")

    def test_lru_eviction(self):
        recovery = FailureRecovery(max_buffer_size=self.max_size, storage_manager_engine=MockStorageEngine())

        recovery.put_in_buffer("A", Block("A", "BlockA", time.time(), False))
        recovery.put_in_buffer("B", Block("B", "BlockB", time.time(), False))
        recovery.put_in_buffer("C", Block("C", "BlockC", time.time(), False))

        # Add one more block to trigger eviction
        recovery.put_in_buffer("D", Block("D", "BlockD", time.time(), False))

        # Verify eviction of the LRU block ("A")
        self.assertIsNone(recovery.get_from_buffer("A"))
        self.assertIsNotNone(recovery.get_from_buffer("B"))
        self.assertIsNotNone(recovery.get_from_buffer("C"))
        self.assertIsNotNone(recovery.get_from_buffer("D"))
        print("[PASS] test_lru_eviction")

    def test_buffer_update(self):
        recovery = FailureRecovery(max_buffer_size=self.max_size, storage_manager_engine=MockStorageEngine())

        recovery.put_in_buffer("A", Block("A", "BlockA", time.time(), False))
        recovery.put_in_buffer("B", Block("B", "BlockB", time.time(), False))
        
        # Access "A" to mark it as recently used
        recovery.get_from_buffer("A")

        # Add blocks to trigger eviction
        recovery.put_in_buffer("C", Block("C", "BlockC", time.time(), False))
        recovery.put_in_buffer("D", Block("D", "BlockD", time.time(), False))

        # Verify "B" was evicted as it is the least recently used
        self.assertIsNotNone(recovery.get_from_buffer("A"))
        self.assertIsNone(recovery.get_from_buffer("B"))
        self.assertIsNotNone(recovery.get_from_buffer("C"))
        self.assertIsNotNone(recovery.get_from_buffer("D"))
        print("[PASS] test_buffer_update")

if __name__ == "__main__":
    print("Starting Unit Tests for FailureRecovery and LRU Buffer")
    unittest.main(verbosity=2)