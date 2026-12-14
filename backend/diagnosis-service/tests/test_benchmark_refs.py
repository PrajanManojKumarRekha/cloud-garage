"""Which branch the model reads each repository at: the one being benchmarked, so it sees the code that is measured."""

from app.api.routes import benchmark_refs


def test_the_benchmarked_repository_is_read_at_the_benchmark_branch():
    payload = {"goal": "g", "sandbox": {"repositoryId": "r1", "ref": "develop"}}

    assert benchmark_refs(payload) == {"r1": "develop"}


def test_without_a_benchmark_or_a_branch_every_repository_is_read_on_its_linked_branch():
    assert benchmark_refs({"goal": "g"}) == {}
    assert benchmark_refs({"goal": "g", "sandbox": {"repositoryId": "r1"}}) == {}
    assert benchmark_refs({"goal": "g", "sandbox": {"repositoryId": "r1", "ref": "  "}}) == {}
    assert benchmark_refs(None) == {}
    assert benchmark_refs({"sandbox": "not an object"}) == {}
