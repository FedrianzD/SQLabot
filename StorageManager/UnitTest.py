import json
from classes import StorageEngine, DataRetrieval, DataWrite, Condition, DataDeletion

def main():
    SE = StorageEngine("StorageManager/data.dat")

    # insert
    # dw = DataWrite('course', ['course_id', 'year', 'coursename', 'description'], None, [16, 2024, 'Test4', 'loremipsumdolotsitamer'])
    # SE.write_block(dw)

    # test delete
    # dv = DataRetrieval(['student'], [],[])
    # db = SE.read_block(dv)
    # for el in db:
    #     json_output = json.dumps(el.data, indent=4)
    #     print(json_output)

    # conditions = [Condition('student_id', '=', 1)]
    # data_deletion = DataDeletion(['student'], conditions)
        
    # affected_rows = SE.delete_block(data_deletion)

    # read
    dv = DataRetrieval(['course'], ['coursename', 'year'],[Condition("course_id", ">", 2)])
    db = SE.read_block(dv)
    # dv = DataRetrieval(['course'], [],[])
    # db = SE.read_block(dv)
    # print(db)

    # db = SE.set_index("test", "gim", "hash")
    for el in db:
        json_output = json.dumps(el.data, indent=4)
        print(json_output)

    # print("affected row:")
    # print(affected_rows)

if __name__ == "__main__":
    main()
