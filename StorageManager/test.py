import os
import pickle
from typing import List, Dict, Union, TypeVar, Generic

# Define a generic type T
T = TypeVar('T')

# Condition class
class Condition:
    def __init__(self, column: str, operation: str, operand: Union[int, str]):
        self.column = column
        self.operation = operation
        self.operand = operand

# DataRetrieval class
class DataRetrieval:
    def __init__(self, table: List[str], column: List[str], conditions: List[Condition]):
        self.table = table
        self.column = column
        self.conditions = conditions

# DataWrite class
class DataWrite(Generic[T]):
    def __init__(self, table: List[str], column: List[str], conditions: List[Condition], new_value: Union[T, None]):
        self.table = table
        self.column = column
        self.conditions = conditions
        self.new_value = new_value

# DataDeletion class
class DataDeletion:
    def __init__(self, table: List[str], conditions: List[Condition]):
        self.table = table
        self.conditions = conditions

# Statistic class
class Statistic:
    def __init__(self, n_r: int, b_r: int, l_r: int, f_r: int, V_a_r: Dict[str, int]):
        self.n_r = n_r
        self.b_r = b_r
        self.l_r = l_r
        self.f_r = f_r
        self.V_a_r = V_a_r

# Define a simple Row type for demonstration purposes
class Row:
    def __init__(self, data: Dict[str, Union[int, float, str]]):
        self.data = data

# StorageManager class
class StorageManager:
    def __init__(self, storage_dir: str = "storage"):
        self.storage_dir = storage_dir
        os.makedirs(storage_dir, exist_ok=True)

    def _get_table_file(self, table_name: str) -> str:
        return os.path.join(self.storage_dir, f"{table_name}.bin")

    def _load_table(self, table_name: str) -> List[Row]:
        table_file = self._get_table_file(table_name)
        if os.path.exists(table_file):
            with open(table_file, "rb") as file:
                return pickle.load(file)
        return []

    def _save_table(self, table_name: str, rows: List[Row]) -> None:
        table_file = self._get_table_file(table_name)
        with open(table_file, "wb") as file:
            pickle.dump(rows, file)

    def read_block(self, data_retrieval: DataRetrieval) -> List[Row]:
        rows = self._load_table(data_retrieval.table[0])
        filtered_rows = []

        for row in rows:
            match = True
            for condition in data_retrieval.conditions:
                column_value = row.data.get(condition.column)
                if condition.operation == "=" and column_value != condition.operand:
                    match = False
                elif condition.operation == "!=" and column_value == condition.operand:
                    match = False
                elif condition.operation == ">" and column_value <= condition.operand:
                    match = False
                elif condition.operation == "<" and column_value >= condition.operand:
                    match = False
                elif condition.operation == ">=" and column_value < condition.operand:
                    match = False
                elif condition.operation == "<=" and column_value > condition.operand:
                    match = False

            if match:
                filtered_rows.append(Row({col: row.data[col] for col in data_retrieval.column}))

        return filtered_rows

    def write_block(self, data_write: DataWrite) -> int:
        rows = self._load_table(data_write.table[0])
        affected_rows = 0

        for row in rows:
            match = True
            for condition in data_write.conditions:
                column_value = row.data.get(condition.column)
                if condition.operation == "=" and column_value != condition.operand:
                    match = False
                elif condition.operation == "!=" and column_value == condition.operand:
                    match = False
                elif condition.operation == ">" and column_value <= condition.operand:
                    match = False
                elif condition.operation == "<" and column_value >= condition.operand:
                    match = False
                elif condition.operation == ">=" and column_value < condition.operand:
                    match = False
                elif condition.operation == "<=" and column_value > condition.operand:
                    match = False

            if match:
                row.data.update(data_write.new_value)
                affected_rows += 1

        if affected_rows == 0:
            # If no existing rows matched, add a new row
            new_row = Row(data_write.new_value)
            rows.append(new_row)
            affected_rows = 1

        self._save_table(data_write.table[0], rows)
        return affected_rows

# Example usage
if __name__ == "__main__":
    storage_manager = StorageManager()

    # Example data write
    conditions = [Condition("StudentID", "=", 1)]
    new_value = {"StudentID": 1, "FullName": "John Doe", "GPA": 3.5}
    data_write = DataWrite(["students"], ["StudentID", "FullName", "GPA"], conditions, new_value)
    affected_rows = storage_manager.write_block(data_write)
    print(f"Number of affected rows: {affected_rows}")

    # Example data retrieval
    data_retrieval = DataRetrieval(["students"], ["StudentID", "FullName", "GPA"], conditions)
    rows = storage_manager.read_block(data_retrieval)
    print(rows)
    for row in rows:
        print(row.data)
