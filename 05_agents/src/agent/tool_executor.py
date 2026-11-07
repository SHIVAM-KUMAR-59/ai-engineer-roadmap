from tools.database_tools import list_tables, describe_table, run_sql

TOOL_MAP = {
    "list_tables": list_tables,
    "describe_table": describe_table,
    "run_sql": run_sql,
}


def execute_tool(tool_name: str, arguments: dict, conn):
    if tool_name not in TOOL_MAP:
        raise ValueError(f"Tool '{tool_name}' is not recognized.")

    tool_function = TOOL_MAP[tool_name]

    if tool_name == "run_sql":
        return tool_function(conn, sql=arguments["query"])

    return tool_function(conn, **arguments)