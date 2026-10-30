from test_recommendations_prompting import build, project

from app.api.repository_files import select_files
from app.recommendations import SourceFile
from app.recommendations.prompting import MAX_FILE_CHARS, MAX_TOTAL_FILE_CHARS


def file(path, content="print('hi')\n"):
    return {"path": path, "content": content}


def paths(selected):
    return [item["path"] for item in selected]


def test_no_candidates_gives_no_files():
    assert select_files([], []) == []


def test_junk_folders_are_skipped():
    candidates = [file("node_modules/x/index.js"), file("web/.git/config"), file("dist/app.js"),
                  file("src/app.py")]
    assert paths(select_files(candidates, [])) == ["src/app.py"]


def test_binary_and_empty_files_are_skipped():
    candidates = [file("logo.png", "PNG"), file("data.bin", "a\0b"), file("empty.py", "  \n"),
                  file("src/app.py")]
    assert paths(select_files(candidates, [])) == ["src/app.py"]


def test_malformed_candidates_are_skipped():
    candidates = [{"path": "a.py"}, {"content": "x"}, {"path": 3, "content": "x"}, "nope", file("ok.py")]
    assert paths(select_files(candidates, [])) == ["ok.py"]


def test_component_source_paths_come_first():
    candidates = [file("README.md"), file("services/orders/app.py"), file("services/billing/app.py")]
    selected = select_files(candidates, ["services/orders"])
    assert paths(selected) == ["services/orders/app.py", "README.md", "services/billing/app.py"]


def test_source_path_matches_whole_folder_names_only():
    candidates = [file("orders-old/app.py"), file("orders/app.py")]
    assert paths(select_files(candidates, ["orders"]))[0] == "orders/app.py"


def test_duplicate_paths_keep_the_first():
    selected = select_files([file("a.py", "first"), file("a.py", "second")], [])
    assert selected == [file("a.py", "first")]


def test_content_is_passed_through_uncut():
    content = "x" * (MAX_FILE_CHARS + 500)
    assert select_files([file("big.py", content)], []) == [file("big.py", content)]


def test_selection_does_not_drop_files_for_size():
    many = [file(f"src/f{i}.py", "x" * MAX_FILE_CHARS) for i in range(10)]
    assert len(many) * MAX_FILE_CHARS > MAX_TOTAL_FILE_CHARS
    assert paths(select_files(many, [])) == paths(many)


def test_a_cut_file_is_reported_by_the_prompt_builder():
    selected = select_files([file("big.py", "x" * (MAX_FILE_CHARS + 500))], [])
    built = build(project(files=[SourceFile(item["path"], item["content"]) for item in selected]))
    assert built.clipped_paths == ("big.py",)
    assert "<files_not_shown>" in built.text


def test_files_over_the_total_budget_are_reported_as_not_included():
    many = select_files([file(f"src/f{i}.py", "x" * MAX_FILE_CHARS) for i in range(10)], [])
    built = build(project(files=[SourceFile(item["path"], item["content"]) for item in many]))
    assert built.omitted_paths
    assert "Not included" in built.text
