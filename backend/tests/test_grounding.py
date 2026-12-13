from app.grounding import filter_grounded, support_score

ARTICLES = [
    {"title": "TSMC to build second Arizona fab", "snippet": "Production will start in 2028."},
    {"title": "Nvidia revenue hits record", "snippet": "Data center revenue rose 112%."},
]


def test_uncited_and_out_of_range_points_are_dropped():
    points = [
        {"text": "No citation", "source_indices": []},
        {"text": "Hallucinated index", "source_indices": [7]},
        {"text": "Bool is not an index", "source_indices": [True]},
        {"text": "", "source_indices": [0]},
        "not a dict",
        {"text": "TSMC Arizona fab production starts 2028", "source_indices": [0, 0, 9]},
    ]
    kept, dropped = filter_grounded(points, ARTICLES)
    assert dropped == 5
    assert kept[0]["source_indices"] == [0]


def test_support_score_rewards_overlap_with_cited_article_only():
    claim = "Nvidia data center revenue rose 112%"
    assert support_score(claim, [ARTICLES[1]]) == 1.0
    assert support_score(claim, [ARTICLES[0]]) < 0.5


def test_weak_support_is_flagged_not_dropped():
    kept, dropped = filter_grounded([{"text": "Nvidia announced a share buyback", "source_indices": [1]}], ARTICLES)
    assert dropped == 0 and kept[0]["weak_support"] is True


def test_non_list_indices_and_empty_claim_handled():
    kept, _ = filter_grounded([{"text": "x", "source_indices": "0"}], ARTICLES)
    assert kept == []
    assert support_score("the and of", ARTICLES) == 0.0
