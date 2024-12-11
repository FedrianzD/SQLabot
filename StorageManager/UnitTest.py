import json
from classes import StorageEngine, DataRetrieval, DataWrite, Condition

def main():
    SE = StorageEngine()

    # insert
    # dw = DataWrite('course', ['course_id', 'year', 'coursename', 'description'], None, [16, 2024, 'Test4', 'loremipsumdolotsitamer'])
    # SE.write_block(dw)

    # read
    dv = DataRetrieval(['course'], ['coursename', 'year'],[Condition("course_id", ">", 5)])
    db = SE.read_block(dv)
    for el in db:
        json_output = json.dumps(el.data, indent=4)
        print(json_output)

if __name__ == "__main__":
    main()
