import unittest
from datetime import datetime, timedelta
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../')))
from StorageManager.classes import StorageEngine, DataWrite
from classes import FailureRecovery, LogEntry, ActionEnum, RecoverCriteria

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
        import os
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
        # self.failure_recovery.get_buffer()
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


if __name__ == "__main__":
    print("Starting Unit Tests for FailureRecovery")
    unittest.main(verbosity=2)

