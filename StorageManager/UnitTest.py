import json
from classes import StorageEngine, DataRetrieval, DataWrite, Condition, DataDeletion

def main():
    SE = StorageEngine("StorageManager/data.dat")

    # insert
    # dw = DataWrite('course', ['course_id', 'year', 'coursename', 'description'], None, [16, 2024, 'Test4', 'loremipsumdolotsitamer'])
    # SE.write_block(dw)

    # read
    # dv = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[Condition("year", "<", 2021), Condition("course_id", ">", 0)])
    dv = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[])
    db = SE.read_block(dv)
    print("Before delete")
    for el in db:
        json_output = json.dumps(el.data, indent=4)
        print(json_output)

    # delete
    dd = DataDeletion('course', [Condition("year", "<", 2021)])
    SE.delete_block(dd)

    # read
    print("After delete")
    dv = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[])
    db = SE.read_block(dv)
    for el in db:
        json_output = json.dumps(el.data, indent=4)
        print(json_output)


if __name__ == "__main__":
    main()
