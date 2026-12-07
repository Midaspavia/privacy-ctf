"""The SQL help next to the editor: GET /api/sql-help, the same for every player.

The examples use two made-up tables, `customers` and `sales`, so they give nothing away about a
challenge. To add an example, add an `_example(...)` to a topic. tests/test_sql_help.py runs every
example in the sandbox, so an example with a mistake stops the tests.
"""

from __future__ import annotations

from .schemas import SqlExample, SqlHelp, SqlMistake, SqlTopic


def _example(title: str, explanation: str, *sql_lines: str) -> SqlExample:
    """One example. The SQL is written line by line, as it appears in the editor."""
    return SqlExample(title=title, sql="\n".join(sql_lines), explanation=explanation)


TOPICS = [
    SqlTopic(
        title="Look at a table",
        examples=[
            _example(
                "All columns, the first rows",
                "Start here: you see the columns and how the values look.",
                "SELECT *",
                "FROM customers",
                "LIMIT 10;",
            ),
            _example(
                "Every value of a column once: DISTINCT",
                "Shows how a column is written, for example as ranges like '[1980-1984]'.",
                "SELECT DISTINCT birth_year",
                "FROM customers;",
            ),
        ],
    ),
    SqlTopic(
        title="Filter rows",
        examples=[
            _example(
                "Rows with one value: WHERE",
                "Text values need single quotes.",
                "SELECT *",
                "FROM customers",
                "WHERE postcode = '8400';",
            ),
            _example(
                "Several conditions: AND, OR",
                "AND: both must be true. OR: one is enough.",
                "SELECT *",
                "FROM customers",
                "WHERE postcode = '8400' AND birth_year = '[1980-1984]';",
            ),
            _example(
                "Part of a text: LIKE",
                "% stands for any text, so this finds every product with 'cream' in its name.",
                "SELECT *",
                "FROM sales",
                "WHERE product LIKE '%cream%';",
            ),
        ],
    ),
    SqlTopic(
        title="Count per group",
        examples=[
            _example(
                "Count rows: COUNT",
                "AS gives the result column a name.",
                "SELECT COUNT(*) AS items",
                "FROM sales",
                "WHERE week = '2026-W03';",
            ),
            _example(
                "Count per value: GROUP BY",
                "One row per postcode, with the number of customers.",
                "SELECT postcode, COUNT(*) AS customers",
                "FROM customers",
                "GROUP BY postcode;",
            ),
            _example(
                "Only some groups: HAVING",
                "WHERE filters the rows before counting, HAVING filters the groups after.",
                "SELECT customer_no, COUNT(*) AS items",
                "FROM sales",
                "GROUP BY customer_no",
                "HAVING COUNT(*) >= 2;",
            ),
        ],
    ),
    SqlTopic(
        title="Combine tables",
        examples=[
            _example(
                "Rows that match in both tables: JOIN",
                "ON says which columns belong together. Rows without a partner disappear.",
                "SELECT c.customer_no, c.postcode, s.week, s.product",
                "FROM sales s",
                "JOIN customers c ON c.customer_no = s.customer_no;",
            ),
            _example(
                "Keep rows without a partner: LEFT JOIN",
                "Finds the customers who never bought anything.",
                "SELECT c.customer_no, c.postcode",
                "FROM customers c",
                "LEFT JOIN sales s ON s.customer_no = c.customer_no",
                "WHERE s.sale_id IS NULL;",
            ),
        ],
    ),
    SqlTopic(
        title="Sort and limit",
        examples=[
            _example(
                "Sort: ORDER BY",
                "DESC puts the largest first. Without it, the smallest comes first.",
                "SELECT *",
                "FROM sales",
                "ORDER BY week DESC;",
            ),
            _example(
                "The first few: ORDER BY and LIMIT",
                "The three customers with the most items.",
                "SELECT customer_no, COUNT(*) AS items",
                "FROM sales",
                "GROUP BY customer_no",
                "ORDER BY items DESC",
                "LIMIT 3;",
            ),
        ],
    ),
]

MISTAKES = [
    SqlMistake(
        problem="Text needs single quotes.",
        wrong="WHERE week = 2026-W03",
        right="WHERE week = '2026-W03'",
    ),
    SqlMistake(
        problem="Anonymized values are ranges, stored as text. Use the range as the table shows it.",
        wrong="WHERE birth_year = 1982",
        right="WHERE birth_year = '[1980-1984]'",
    ),
    SqlMistake(
        problem="A hidden value is the text '*', so it needs quotes too.",
        wrong="WHERE product = *",
        right="WHERE product = '*'",
    ),
    SqlMistake(
        problem="An empty value is NULL, and = NULL is never true.",
        wrong="WHERE week = NULL",
        right="WHERE week IS NULL",
    ),
    SqlMistake(
        problem="A JOIN without ON pairs every row with every other row.",
        wrong="FROM sales JOIN customers",
        right="FROM sales JOIN customers ON customers.customer_no = sales.customer_no",
    ),
    SqlMistake(
        problem="A column next to COUNT needs GROUP BY, otherwise you get a single row.",
        wrong="SELECT postcode, COUNT(*) FROM customers",
        right="SELECT postcode, COUNT(*) FROM customers GROUP BY postcode",
    ),
]

SQL_HELP = SqlHelp(
    intro=(
        "The examples use two made-up tables, customers and sales. Change the names to the tables "
        "of this challenge. “Use” puts an example in the editor, in place of your query."
    ),
    topics=TOPICS,
    mistakes=MISTAKES,
    moreLabel="SQLite: the SELECT statement",
    moreUrl="https://www.sqlite.org/lang_select.html",
)
