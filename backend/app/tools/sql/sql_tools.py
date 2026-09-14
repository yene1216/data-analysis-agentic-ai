"""SQL tools with strict read-only enforcement and injection prevention."""
from __future__ import annotations
import re
from app.agent.tool_registry import Tool
from app.core.exceptions import SQLSecurityError


# Only these top-level statements are allowed
ALLOWED_STATEMENTS = {"SELECT", "WITH", "EXPLAIN"}

# Dangerous keywords that must never appear
FORBIDDEN_PATTERNS = [
    r"\bDROP\b", r"\bDELETE\b", r"\bTRUNCATE\b", r"\bALTER\b",
    r"\bCREATE\b", r"\bUPDATE\b", r"\bINSERT\b", r"\bREPLACE\b",
    r"\bGRANT\b", r"\bREVOKE\b", r"\bEXEC\b", r"\bEXECUTE\b",
    r"\bXP_\w+",  # SQL Server extended procs
    r"--",  # inline comment (potential injection)
    r"/\*",  # block comment
]


def validate_sql_security(sql: str) -> tuple[bool, str]:
    """
    Validate that SQL is read-only.
    Returns (is_safe, reason).
    """
    sql_upper = sql.upper().strip()

    # Check forbidden patterns
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, sql_upper, re.IGNORECASE):
            match = re.search(pattern, sql_upper, re.IGNORECASE)
            return False, f"Forbidden SQL pattern detected: '{match.group()}'"

    # Must start with an allowed statement
    first_word = sql_upper.split()[0] if sql_upper.split() else ""
    if first_word not in ALLOWED_STATEMENTS:
        return False, f"Only SELECT/WITH/EXPLAIN are allowed. Got: '{first_word}'"

    return True, "OK"


class GenerateSQLTool(Tool):
    name = "generate_sql"
    description = "Generate a read-only SQL query description for a given analytical task. Produces a query that can then be validated and executed."
    input_schema = {
        "type": "object",
        "properties": {
            "task_description": {"type": "string", "description": "Natural language description of what the SQL should do"},
            "table_name": {"type": "string", "description": "Target table or dataset name"},
            "columns": {"type": "array", "items": {"type": "string"}, "description": "Available column names"},
            "sql": {"type": "string", "description": "The SQL query to generate"},
        },
        "required": ["task_description", "table_name", "sql"],
    }

    async def execute(self, task_description: str, table_name: str, sql: str, columns: list[str] | None = None) -> dict:
        is_safe, reason = validate_sql_security(sql)
        if not is_safe:
            return {
                "error": f"SQL security violation: {reason}",
                "sql": sql,
                "is_safe": False,
            }
        return {
            "task": task_description,
            "table": table_name,
            "sql": sql,
            "is_safe": True,
            "security_note": "Query validated as read-only (SELECT only)",
        }


class ValidateSQLTool(Tool):
    name = "validate_sql"
    description = "Validate a SQL query for safety (read-only) and basic syntax."
    input_schema = {
        "type": "object",
        "properties": {
            "sql": {"type": "string"},
        },
        "required": ["sql"],
    }

    async def execute(self, sql: str) -> dict:
        is_safe, reason = validate_sql_security(sql)
        return {
            "sql": sql,
            "is_safe": is_safe,
            "validation_result": reason,
            "char_count": len(sql),
        }


class ExecuteDuckDBQueryTool(Tool):
    name = "execute_readonly_sql"
    description = "Execute a read-only SQL query against an in-memory dataset using DuckDB. Only SELECT queries are allowed."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "sql": {"type": "string", "description": "SELECT query. Use 'dataset' as the table name."},
            "limit": {"type": "integer", "default": 1000},
        },
        "required": ["dataset_id", "sql"],
    }

    async def execute(self, dataset_id: str, sql: str, limit: int = 1000) -> dict:
        from app.tools.analysis.inspect_tools import get_dataset
        import duckdb
        import numpy as np

        # Security gate
        is_safe, reason = validate_sql_security(sql)
        if not is_safe:
            return {"error": f"SQL rejected: {reason}", "sql": sql}

        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        # Inject LIMIT if not present
        sql_limited = sql.rstrip(";")
        if "LIMIT" not in sql_limited.upper():
            sql_limited += f" LIMIT {limit}"

        try:
            conn = duckdb.connect(":memory:")
            conn.register("dataset", df)
            result_df = conn.execute(sql_limited).fetchdf()
            conn.close()

            # Clean result
            result_df = result_df.where(result_df.notna(), None)
            records = result_df.to_dict(orient="records")
            # JSON safety
            clean = []
            for row in records:
                clean.append({
                    k: (int(v) if isinstance(v, np.integer) else
                        (float(v) if isinstance(v, np.floating) and not (np.isnan(v) or np.isinf(v)) else
                        (None if isinstance(v, float) and (np.isnan(v) or np.isinf(v)) else
                        (str(v) if not isinstance(v, (str, bool, int, float, type(None))) else v))))
                    for k, v in row.items()
                })

            return {
                "sql": sql_limited,
                "row_count": len(clean),
                "columns": list(result_df.columns),
                "data": clean,
            }
        except Exception as e:
            return {"error": f"SQL execution error: {str(e)}", "sql": sql_limited}
