from typing import List, Optional
import os
import pickle
from typing import List, Dict, Union, TypeVar, Generic

T = TypeVar('T')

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
                filtered_column = {col: row.get(col) for col in data_retrieval.column}
                res.append(Row(filtered_column))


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

# insert dan read
import json
s = StorageEngine()
dw = DataWrite('course', ['course_id', 'year', 'coursename', 'description'], None, [16, 2024, 'Test4', 'loremipsumdolotsitamer'])
s.write_block(dw)
dv = DataRetrieval(['course'], ['coursename', 'year'],[Condition("course_id", ">", 5)])
db = s.read_block(dv)
for el in db:
    json_output = json.dumps(el.data, indent=4)
    print(json_output)