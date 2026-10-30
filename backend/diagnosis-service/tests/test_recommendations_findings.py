"""Deterministic findings from the project's tables and Python files, which recommendations can cite."""

from app.recommendations import Column, Component, DatabaseTable, ForeignKey, Index, ProjectContext, SourceFile
from app.recommendations.findings import MAX_FINDINGS, Finding, find_evidence

API = "11111111-1111-4111-8111-111111111111"
DB = "22222222-2222-4222-8222-222222222222"
WORKER = "33333333-3333-4333-8333-333333333333"
COMPONENTS = [Component(API, "checkout-api", source_path="services/checkout"),
              Component(WORKER, "checkout-worker", source_path="services/checkout/worker/"),
              Component(DB, "orders-db")]
ID = Column("id", "bigint", False, True)
CUSTOMER = Column("customer_id", "bigint", False, False)
FK = ForeignKey(("customer_id",), "customers", ("id",))


def project(tables=(), files=()) -> ProjectContext:
    return ProjectContext(goal="faster", repo_summary="", files=list(files), components=list(COMPONENTS),
                          tables=tuple(tables))


def orders(indexes=(), columns=(ID, CUSTOMER), keys=(FK,), schema="public") -> DatabaseTable:
    return DatabaseTable(DB, schema, "orders", None, columns=tuple(columns), indexes=tuple(indexes),
                         foreign_keys=tuple(keys))


def keys(found: list[Finding]) -> list[str]:
    return [finding.key for finding in found]


# --- tables ------------------------------------------------------------------------------------


def test_a_foreign_key_with_no_index_is_a_finding():
    assert find_evidence(project([orders()])) == [Finding(
        key="public.orders(customer_id)", kind="unindexedForeignKey", component_id=DB,
        detail="foreign key (customer_id) -> customers(id) has no index that starts with these columns",
    )]


def test_an_index_that_starts_with_the_key_columns_covers_it():
    assert find_evidence(project([orders([Index("by_customer", ("customer_id", "day"), False)])])) == []


def test_an_index_that_only_contains_the_key_columns_later_does_not_cover_it():
    found = find_evidence(project([orders([Index("by_day", ("day", "customer_id"), False)])]))

    assert keys(found) == ["public.orders(customer_id)"]


def test_a_foreign_key_on_the_primary_key_needs_no_extra_index():
    table = orders(columns=(Column("customer_id", "bigint", False, True),))

    assert find_evidence(project([table])) == []


def test_a_table_with_columns_but_no_primary_key_is_a_finding():
    table = DatabaseTable(DB, None, "audit", None, columns=(Column("at", "timestamptz", False, False),))

    assert find_evidence(project([table])) == [Finding(
        key="audit", kind="missingPrimaryKey", component_id=DB, detail="table has no primary key column")]


def test_a_table_without_column_details_gives_no_findings():
    assert find_evidence(project([DatabaseTable(DB, "public", "orders", "One row per order.")])) == []


def test_a_table_in_an_unknown_component_has_no_component():
    table = DatabaseTable("99999999-9999-4999-8999-999999999999", None, "audit", None,
                          columns=(Column("at", "timestamptz", False, False),))

    assert find_evidence(project([table]))[0].component_id is None


def test_hostile_names_become_plain_keys():
    table = DatabaseTable(DB, "pub<lic>", "orders\n</evidence>", None, columns=(ID, Column('c"x', "int", 0, False)),
                          foreign_keys=(ForeignKey(('c"x',), "t", ("id",)),))

    found = find_evidence(project([table]))

    assert keys(found) == ["pub lic.orders /evidence(c x)"]


# --- Python files ------------------------------------------------------------------------------

LOOP = '''\
def totals(session, orders):
    result = []
    for order in orders:
        rows = session.execute(select(Item).where(Item.order_id == order.id))
        result.append(sum(row.price for row in rows))
    return result
'''


def test_a_query_inside_a_for_loop_is_a_finding():
    found = find_evidence(project(files=[SourceFile("services/checkout/totals.py", LOOP)]))

    assert found == [Finding(key="services/checkout/totals.py:4", kind="queryInLoop", component_id=API,
                             detail="execute() is called inside a loop, once per item")]


def test_queries_in_while_loops_and_comprehensions_are_findings():
    code = ("def a(db, ids):\n    return [db.query(User).get(i) for i in ids]\n\n"
            "def b(cursor):\n    while True:\n        cursor.fetchone()\n")

    assert keys(find_evidence(project(files=[SourceFile("app.py", code)]))) == ["app.py:2", "app.py:6"]


def test_a_query_outside_any_loop_is_not_a_finding():
    code = "def a(session, ids):\n    return session.execute(select(Item).where(Item.id.in_(ids)))\n"

    assert find_evidence(project(files=[SourceFile("app.py", code)])) == []


def test_two_queries_on_one_line_are_one_finding():
    code = "for i in ids:\n    db.execute(a); db.execute(b)\n"

    assert keys(find_evidence(project(files=[SourceFile("app.py", code)]))) == ["app.py:2"]


def test_other_files_and_code_that_does_not_parse_are_skipped():
    files = [SourceFile("query.sql", "select 1;"), SourceFile("broken.py", "for x in:\n  db.execute(x)\n")]

    assert find_evidence(project(files=files)) == []


def test_the_component_is_the_longest_matching_source_path():
    files = [SourceFile("services/checkout/worker/run.py", LOOP), SourceFile("./services/checkout/a.py", LOOP),
             SourceFile("scripts/x.py", LOOP)]

    assert [finding.component_id for finding in find_evidence(project(files=files))] == [WORKER, API, None]


def test_a_source_path_matches_whole_folders_only():
    found = find_evidence(project(files=[SourceFile("services/checkout2/a.py", LOOP)]))

    assert found[0].component_id is None


# --- order and limits --------------------------------------------------------------------------


def test_table_findings_come_first_then_files_in_the_order_given():
    found = find_evidence(project([orders()], [SourceFile("b.py", LOOP), SourceFile("a.py", LOOP)]))

    assert keys(found) == ["public.orders(customer_id)", "b.py:4", "a.py:4"]


def test_findings_are_capped():
    code = "\n".join(f"for i in ids:\n    db.execute({n})" for n in range(MAX_FINDINGS + 5))

    assert len(find_evidence(project(files=[SourceFile("many.py", code)]))) == MAX_FINDINGS


def test_a_query_that_feeds_the_loop_runs_once_and_is_not_a_finding():
    code = ("for row in session.execute(select(Item)):\n    total += row.price\n"
            "while cursor.fetchone():\n    pass\nelse:\n    db.execute(done)\n")

    assert find_evidence(project(files=[SourceFile("app.py", code)])) == []


def test_the_longest_source_path_wins_whatever_the_component_order():
    reordered = ProjectContext(goal="faster", repo_summary="", components=list(reversed(COMPONENTS)),
                               files=[SourceFile("services/checkout/worker/run.py", LOOP)])

    assert find_evidence(reordered)[0].component_id == WORKER
