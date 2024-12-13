import sys
import os

current = os.path.dirname(os.path.realpath(__file__))
parent = os.path.dirname(current)
sys.path.append(parent)

import time, threading
from classes import ConcurrencyControlManager, Action
from dataclasses import dataclass
import argparse
import json
from typing import Optional
from FailureRecovery.classes import *


@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count


@dataclass
class RowWithPrimaryKey:
    primary_key: dict
    data: dict
    new: Optional[any] = None
    table: Optional[str] = None
    column: Optional[str] = None


class SQLabot:
    def __init__(self):
        self.failureRecovery = FailureRecovery()
        self.concurrencyControlManager = ConcurrencyControlManager(self.failureRecovery)
        self.threads = []
        self.finished = 0

    def run_rows(self, rows, actions):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        print("Starting Transaction ID: ", transaction_id)
        for row, action in zip(rows.data, actions):
            action_enum = Action.READ if action == "READ" else Action.WRITE
            response = self.concurrencyControlManager.validate_object(
                row, transaction_id, action_enum
            )
            time.sleep(1)

            if not response.allowed:
                print(
                    f"Transaction {transaction_id} denied access to row {row.id} for {action.name}"
                )
                new_transaction_thread = threading.Thread(
                    target=self.run_rows, args=(Rows([row], 1),)
                )
                self.threads.append(new_transaction_thread)
                new_transaction_thread.start()
                return

        if response.allowed:
            print(f"Transaction {transaction_id} completed successfully")
            with self.concurrencyControlManager.lock:
                if transaction_id in self.concurrencyControlManager.transactions:
                    self.concurrencyControlManager.end_transaction(transaction_id)
            self.finished += 1


parser = argparse.ArgumentParser()
parser.add_argument("-p", type=str, help="Protocol to use (LB, TB, MB)")
parser.add_argument("-tc", type=int, help="Test case number to run (1, 2, 3, 4)")

if __name__ == "__main__":
    args = parser.parse_args()
    p = args.p
    tc = args.tc

    if p == None or tc == None:
        print("Invalid arguments")
        parser.print_help()
        exit()

    if p not in ["LB", "TB", "MB"]:
        print("Invalid protocol")
        parser.print_help()
        exit()

    if tc not in [1, 2, 3, 4]:
        print("Invalid test case number")
        parser.print_help()
        exit()

    # Load test cases
    with open(f"tc-{tc}.json") as f:
        test_case = json.load(f)

    # print(test_case)
    # print(test_case["name"])
    actions_data = test_case["actions"]

    rows_data = []
    for rows, actions in zip(test_case["rows"], actions_data):
        rows_value = []
        for row, action in zip(rows["data"], actions):
            if action == "READ":
                rows_value.append(RowWithPrimaryKey(row["primary_key"], row["data"]))
            else:
                rows_value.append(
                    RowWithPrimaryKey(
                        row["primary_key"],
                        row["data"],
                        row["new"],
                        row["table"],
                        row["column"],
                    )
                )

        rows_data.append(Rows(rows_value, rows["count"]))

    # print(rows_data)

    # print(actions_data)

    # Instantiate SQLabot and run transactions
    sqlabot = SQLabot()
    threads = []
    for i in range(len(rows_data)):
        thread = threading.Thread(
            target=sqlabot.run_rows, args=(rows_data[i], actions_data[i])
        )
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    # for rows in [rows1, rows2]:
    #     thread = threading.Thread(target=sqlabot.run_rows, args=(rows,))
    #     threads.append(thread)
    #     thread.start()

    # for thread in threads:
    #     thread.join()
