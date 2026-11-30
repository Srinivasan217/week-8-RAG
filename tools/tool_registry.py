
import ast
import operator
import sqlite3
from pathlib import Path


# Database location
DB_PATH = Path(__file__).resolve().parent.parent / "memory" / "sales.db"


# ---------------------------
# 1. Initialize sales database
# ---------------------------
def initialize_sales_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                month TEXT PRIMARY KEY,
                amount REAL NOT NULL
            )
        """)

        sample_data = [
            ("January", 420000),
            ("February", 450000),
            ("March", 482000),
            ("April", 510000),
        ]

        conn.executemany(
            "INSERT OR IGNORE INTO sales (month, amount) VALUES (?, ?)",
            sample_data
        )


# ---------------------------
# 2. Query sales (READ)
# ---------------------------
def query_sales(month: str):
    initialize_sales_db()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "SELECT amount FROM sales WHERE month = ?",
            (month.capitalize(),)
        )
        result = cursor.fetchone()

    if result is None:
        return {"error": f"No sales data found for {month}"}

    return {"month": month.capitalize(), "sales": result[0]}


# ---------------------------
# 3. Search knowledge base
# ---------------------------
KNOWLEDGE_BASE = [
    "Annual leave allowance is 20 days.",
    "Sick leave allowance is 10 days.",
    "Casual leave allowance is 6 days.",
    "Sales reports are reviewed monthly.",
]


def search_kb(query: str):
    matches = [
        item for item in KNOWLEDGE_BASE
        if any(word.lower() in item.lower()
               for word in query.split())
    ]

    if not matches:
        return {"results": ["No matching knowledge found."]}

    return {"results": matches}


# ---------------------------
# 4. Safe calculator
# ---------------------------
_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def _safe_math(node):
    if isinstance(node, ast.Expression):
        return _safe_math(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numeric values are allowed.")

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)

        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError("Operator not allowed.")

        left = _safe_math(node.left)
        right = _safe_math(node.right)

        # Prevent excessive exponentiation
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent too large.")

        result = _ALLOWED_OPERATORS[op_type](left, right)

        if abs(result) > 1e100:
            raise ValueError("Result too large.")

        return result

    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.USub):
            return -_safe_math(node.operand)

        if isinstance(node.op, ast.UAdd):
            return _safe_math(node.operand)

    raise ValueError("Invalid mathematical expression.")


def calculate(expression: str):
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_math(tree)
        return {"expression": expression, "result": result}

    except Exception as exc:
        return {"error": str(exc)}


# ---------------------------
# 5. Draft email (MOCK)
# ---------------------------
def draft_email(to: str, subject: str, body: str):
    return {
        "status": "draft_created",
        "to": to,
        "subject": subject,
        "body": body,
        "message": "Mock email draft created. Nothing was sent."
    }


# ---------------------------
# 6. JSON tool schemas
# ---------------------------
TOOL_SCHEMAS = [
    {
        "name": "query_sales",
        "description": "Read sales data for a specified month.",
        "parameters": {
            "type": "object",
            "properties": {
                "month": {
                    "type": "string",
                    "description": "Month name, for example March."
                }
            },
            "required": ["month"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_kb",
        "description": "Search the business knowledge base.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"}
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "calculate",
        "description": "Calculate a safe mathematical expression.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {"type": "string"}
            },
            "required": ["expression"],
            "additionalProperties": False,
        },
    },
    {
        "name": "draft_email",
        "description": "Create a mock email draft without sending it.",
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
            "additionalProperties": False,
        },
    },
]


# ---------------------------
# 7. Tool registry
# ---------------------------
TOOL_REGISTRY = {
    "query_sales": query_sales,
    "search_kb": search_kb,
    "calculate": calculate,
    "draft_email": draft_email,
}


def execute_tool(tool_name: str, arguments: dict):
    if tool_name not in TOOL_REGISTRY:
        return {"error": f"Unknown tool: {tool_name}"}

    try:
        return TOOL_REGISTRY[tool_name](**arguments)

    except Exception as exc:
        return {"error": str(exc)}
