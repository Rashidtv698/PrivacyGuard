from backend.comparison import compare_clauses


def test_version_comparison_with_known_edits():
    before = [
        {"text": "We share your account information with advertising partners."},
        {"text": "We retain your account information for 30 days after closure."},
        {"text": "Our servers use encrypted storage."},
        {"text": "Our servers use encrypted storage."},
    ]
    after = [
        {"text": "Our servers use encrypted storage."},
        {"text": "We retain your account information for 90 days after closure."},
        {"text": "Children under 13 cannot register."},
    ]
    changes = compare_clauses(before, after)
    assert [c["kind"] for c in changes] == [
        "removed", "modified", "unchanged", "removed", "added"
    ]
    assert changes[1]["before"] == before[1]
    assert changes[1]["after"] == after[1]
