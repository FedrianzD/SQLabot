import time, threading
from classes import ConcurrencyControlManager, Row, Action

class Rows:
    def __init__(self, data, actions):
        self.data = data
        self.actions = actions

class SQLabot:
    def __init__(self):
        self.concurrencyControlManager = ConcurrencyControlManager()

    def run_rows(self, rows):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        for row, action in zip(rows.data, rows.actions):
            action_enum = Action.READ if action == 'R' else Action.WRITE
            response = self.concurrencyControlManager.validate_object(row, transaction_id, action=action_enum)
            print("Transaction ID: ", transaction_id)
            print(response)
            time.sleep(1)

        self.concurrencyControlManager.end_transaction(transaction_id)

if __name__ == "__main__":
    rows1 = Rows(
        data=[
            Row(id=1, data={"name": "B"}), 
            Row(id=5, data={"name": "A"})
        ],
        actions=['R', 'W']
    )

    rows2 = Rows(
        data=[
            Row(id=2, data={"name": "B"}), 
            Row(id=4, data={"name": "B"}), 
            Row(id=6, data={"name": "A"}), 
            Row(id=7, data={"name": "A"})
        ],
        actions=['R', 'W', 'R', 'W']
    )

    # rows1 = Rows(
    #     data=[
    #         Row(id=1, data={"name": "Q"}), 
    #         Row(id=3, data={"name": "Q"})
    #     ],
    #     actions=['R', 'W']
    # )

    # rows2 = Rows(
    #     data=[
    #         Row(id=2, data={"name": "Q"})
    #     ],
    #     actions=['W']
    # )

    # rows1 = Rows(
    #     data=[
    #         Row(id=3, data={"name": "Y"}),  # T1 read(Y)
    #         Row(id=9, data={"name": "X"})   # T1 read(X)
    #     ],
    #     actions=['R', 'R']
    # )

    # rows2 = Rows(
    #     data=[
    #         Row(id=2, data={"name": "Y"}),  # T2 read(Y)
    #         Row(id=7, data={"name": "Z"})   # T2 abort
    #     ],
    #     actions=['R', 'R']  # A represents abort
    # )

    # rows3 = Rows(
    #     data=[
    #         Row(id=4, data={"name": "Y"}),  # T3 write(Y)
    #         Row(id=5, data={"name": "Z"}),   # T3 write(Z)
    #         Row(id=11, data={"name": "W"})  # T4 write(X)
    #     ],
    #     actions=['W', 'W', 'W']
    # )

    # rows4 = Rows(
    #     data=[
    #         Row(id=10, data={"name": "W"})
    #     ],
    #     actions=['R']
    # )

    # rows5 = Rows(
    #     data=[
    #         Row(id=1, data={"name": "X"}),  # T5 read(X)
    #         Row(id=6, data={"name": "Z"}), # T5 write(W)
    #         Row(id=13, data={"name": "Y"}),  # T5 write(Z)
    #         Row(id=14, data={"name": "Z"})  # T5 write(Z)
    #     ],
    #     actions=['R', 'R', 'W', 'W']
    # )


    # Instantiate SQLabot and run transactions
    sqlabot = SQLabot()
    threads = []
    for rows in [rows1, rows2]:
        thread = threading.Thread(target=sqlabot.run_rows, args=(rows,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()