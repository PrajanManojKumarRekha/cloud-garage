from test_recommendations_prompting import build, project

import pytest

from app.api.repository_files import is_setup_file, looks_like_secret_file, select_files, usable_path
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


def test_files_over_the_total_budget_are_reported_as_partial_excerpts():
    many = select_files([file(f"src/f{i}.py", "x" * MAX_FILE_CHARS) for i in range(10)], [])
    built = build(project(files=[SourceFile(item["path"], item["content"]) for item in many]))
    assert built.omitted_paths == ()
    assert len(built.clipped_paths) == 10
    assert "Cut off" in built.text


@pytest.mark.parametrize("name", [
    ".env", ".env.local", ".ENV.production", "server.pem", "tls.key", "store.p12", "cert.pfx", "keystore.jks",
    "id_rsa", "id_ed25519", "terraform.tfstate", "prod.tfvars", "credentials.json", "secrets.yml", "secrets",
    "credential.properties", ".npmrc", ".pypirc", ".netrc", ".htpasswd",
])
def test_files_that_look_like_they_hold_credentials_are_recognised(name):
    assert looks_like_secret_file(name)
    assert not usable_path(f"src/config/{name}")


@pytest.mark.parametrize("name", [
    ".env.example", ".env.sample", ".env.template", "app.py", "secrets.py", "credentials.py", "README.md",
    "environment.ts", "keyboard.py", "monkey.js", "id_rsa.example",
])
def test_ordinary_files_and_templates_are_not_treated_as_secrets(name):
    assert not looks_like_secret_file(name)
    assert usable_path(f"src/{name}")


@pytest.mark.parametrize("path, expected", [
    ("README.md", True), ("readme", True), ("package.json", True), ("/pom.xml", True), ("Dockerfile", True),
    ("pyproject.toml", True), ("requirements-dev.txt", True), ("docker-compose.override.yml", True),
    ("build.gradle.kts", True), ("go.mod", True),
    ("docs/README.md", False), ("src/Makefile", False), ("app.py", False), ("notes.txt", False),
])
def test_only_root_level_setup_files_are_setup_files(path, expected):
    assert is_setup_file(path) is expected
