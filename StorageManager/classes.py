from typing import List, Optional
import os
import pickle
from typing import List, Dict, Union, TypeVar, Generic

T = TypeVar('T')

# Masih akan banyak revisi, nanti akan perblock dan di-handle oleh storage manager

class Condition:
    """
    Condition dipakai untuk menandakan kondisi apa yang digunakan untuk memilih data\n
    Misal jika SELECT * FROM x WHERE x.a > 50, pakai Condition(a, '>', 50)
    """
    def __init__(self, col: str, op: str, operand: str|int):
        self.column = col
        if op in Condition.allowedOps:
            self.operator = op
        self.operand = operand
    
    allowedOps = ['=', '<>', '>', '>=', '<', '<=']
    

class DataWrite:
    """
    DataWrite dipakai untuk mengupdate atau menginsert data\n
    Kalau mau insert, ```condition``` nya ```None```, dan pastikan column dan new_val yang terkait urutannya sama\n
    NOTE: cuma bisa insert/update ke satu table (sementara beda dengan spek)
    """
    def __init__(self, table: str, column: List[str], condition: Optional[List[Condition]], new_val: List[any]):
        self.table = table
        self.column = column
        self.condition = condition
        self.new_val = new_val

class DataRetrieval:
    """
    DataRetrieval dipakai untuk parameter membaca data\n
    """
    def __init__(self, table: List[str], column: List[str], conditions: List[Condition]):
        self.table = table
        self.column = column
        self.conditions = conditions

class Row:
    """
    Row merepresentasikan 1 record\n
    """
    def __init__(self, data: Dict[str, Union[int, float, str]]):
        self.data = data        

class DataDeletion:
    def __init__(self, table: List[str], conditions: List[Condition]):
        self.table = table
        self.conditions = conditions

class Statistic:
    def __init__(self, n_r: int, b_r: int, l_r: int, f_r: int, V_a_r: Dict[str, int]):
        self.n_r = n_r
        self.b_r = b_r
        self.l_r = l_r
        self.f_r = f_r
        self.V_a_r = V_a_r


class StorageEngine:
    type_emptyval = {
        'int': int(),
        'float': float(),
        'char': str(),
        'varchar': str()
    }

    def _read_database(self):
        try:
            f = open('data.dat', 'rb')
        except IOError:
            fd = os.open('data.dat', os.O_RDWR | os.O_CREAT)
            f = os.fdopen(fd, 'rb') 
        db = pickle.load(f)
        f.close()
        return db;

    def read_block(self, data_retrieval: DataRetrieval) -> List[Row]:
        db = self._read_database()
        rows = [db[table]['rows'] for table in data_retrieval.table][0]
        # rows = self._load_table(data_retrieval.table[0])
        res = []

        for row in rows:
            match = True
            for condition in data_retrieval.conditions:
                column_value = row.get(condition.column)
                if(column_value is None):
                    match = False
                    break
                if condition.operator == "=" and column_value != condition.operand:
                    match = False
                elif condition.operator == "!=" and column_value == condition.operand:
                    match = False
                elif condition.operator == ">" and column_value <= condition.operand:
                    match = False
                elif condition.operator == "<" and column_value >= condition.operand:
                    match = False
                elif condition.operator == ">=" and column_value < condition.operand:
                    match = False
                elif condition.operator == "<=" and column_value > condition.operand:
                    match = False

            if match:
                if(len(data_retrieval.column)>0):
                    row = {col: row.get(col) for col in data_retrieval.column}
                res.append(Row(row))


        return res

    def _save_database(self, db: dict):
        try:
            f = open('data.dat', 'wb')
        except IOError:
            fd = os.open('data.dat', os.O_RDWR | os.O_CREAT)
            f = os.fdopen(fd, 'wb') 
        pickle.dump(db, f)
        f.flush() 
        os.fsync(f.fileno()) # biar atomic(?)
        f.close()
        print("Database written to disk") # for testing purposes

    def evaluate(self, conditions: List[Condition], row: dict):
        for cond in conditions:
            if (cond.operator == '='):
                return(row[cond.column] == cond.operand)
            elif (cond.operator == '<>'):
                return(row[cond.column] != cond.operand)
            elif (cond.operator == '>'):
                return(row[cond.column] > cond.operand)
            elif (cond.operator == '>='):
                return(row[cond.column] >= cond.operand)
            elif (cond.operator == '<'):
                return(row[cond.column] < cond.operand)
            elif (cond.operator == '<='):
                return(row[cond.column] <= cond.operand)
        

    def write_block(self, data_write: DataWrite):
        db = self._read_database()
        if (data_write.condition is None): # insert
            for table in db:
                if (table == data_write.table.lower()):
                    tablecols = [item[0] for item in db[table]['columns']]
                    newrow = {}
                    for i in range (len(tablecols)):
                        try:
                            i = data_write.column.index(tablecols[i])
                            newrow[data_write.column[i]] = data_write.new_val[i]
                        except:
                            newrow[tablecols[i]] = self.type_emptyval[db[table]['columns'][i][1][:7]]
                    db[table]['rows'].append(newrow)
                else:
                    pass
        else: # update
            for table in db:
                if (table == data_write.table.lower()):
                    tablecols = [item[0] for item in db[table]['columns']]
                    for i in range (len(db[table]['rows'])):
                        try:
                            if (self.evaluate(data_write.condition, db[table]['rows'][i])):
                                for j in range(len(data_write.column)):
                                    if (data_write.column[j] in tablecols):
                                        db[table]['rows'][i][data_write.column[j]] = data_write.new_val[j]
                        except:
                            print("Wrong operators")
                            return False
                else:
                    pass
        self._save_database(db)
        return True

    def get_stats(self, table: str):
        # untuk sekarang, block hanya 1 dan file hanya 1
        db = self._read_database()

        table_data = db[table]
        rows = table_data['rows']
        columns = table_data['columns']

        type_sizes = {
            'int': 4,
            'float': 4,
            'char': 1,
            'varchar': lambda n: n
        }

        n_r = len(rows)
        b_r = 1
        
        total_length = 0
        for row in rows:
            for col, value in zip(columns, row.values()):
                col_name, col_type, col_info = col
                if col_type.startswith('varchar'):
                    max_length = int(col_type.split('(')[1].strip(')'))
                    total_length += type_sizes['varchar'](len(value) if isinstance(value, str) else max_length)
                elif col_type in type_sizes:
                    total_length += type_sizes[col_type]

        l_r = total_length // n_r
        f_r = n_r // b_r
        
        column_distinct_vals = {column[0]: set() for column in columns}

        for row in rows:
            for column in columns:
                column_name = column[0]
                value = row.get(column_name)
                if value is not None:
                    column_distinct_vals[column_name].add(value)

        V_a_r = {column: len(values) for column, values in column_distinct_vals.items()}

        return Statistic(n_r, b_r, l_r, f_r, V_a_r)