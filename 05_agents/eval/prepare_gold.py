
import json
import sqlite3


MAX_ROWS = 50


def prepare_gold_results():
    with open("eval/questions.json") as file:
        questions = json.load(file)

    conn = sqlite3.connect("data/original/Chinook.sqlite")
    gold_results = {}

    try:
        for question in questions:
            gold_sql = question["gold_sql"]

            if gold_sql is None:
                continue

            cursor = conn.execute(gold_sql)

            columns = [description[0] for description in cursor.description]

            # Fetch one extra row to detect truncation.
            rows = cursor.fetchmany(MAX_ROWS + 1)

            truncated = len(rows) > MAX_ROWS
            rows = rows[:MAX_ROWS]

            gold_results[question["id"]] = {
                "columns": columns,
                "rows": rows,
                "truncated": truncated,
            }

    finally:
        conn.close()

    with open("eval/gold_results.json", "w") as file:
        json.dump(gold_results, file, indent=2)

    print(f"Generated gold results for {len(gold_results)} questions.")


if __name__ == "__main__":
    prepare_gold_results()
