from jobfeed.feed import (
    dedupe,
    fresher_feed,
    is_fresher,
    load,
    min_years,
    normalize_city,
    search,
)


def _job(
    *,
    id="J1",
    title="Data Analyst",
    company="Acme Labs",
    city="Pune",
    experience="Fresher",
    posted_on="2026-11-10",
    url="https://jobs.example.com/1",
):
    return {
        "id": id,
        "title": title,
        "company": company,
        "city": city,
        "experience": experience,
        "posted_on": posted_on,
        "url": url,
    }


def test_normalize_city_aliases_and_whitespace():
    assert normalize_city("  bangalore ") == "Bengaluru"
    assert normalize_city("GURGAON") == "Gurugram"
    assert normalize_city("delhi") == "New Delhi"
    assert normalize_city("navi   mumbai") == "Mumbai"
    assert normalize_city("  hyderabad ") == "Hyderabad"


def test_min_years_and_is_fresher_edge_cases():
    assert min_years("Fresher") == 0
    assert min_years("Freshers welcome") == 0
    assert min_years("Internship") == 0
    assert min_years("0 to 1 year") == 0
    assert min_years("No experience listed") is None

    assert is_fresher(_job(experience="Fresher")) is True
    assert is_fresher(_job(experience="Internship")) is True
    assert is_fresher(_job(experience="0-2 yrs")) is True
    assert is_fresher(_job(experience="1-3 years")) is True
    assert is_fresher(_job(experience="2+ years")) is False
    assert is_fresher(_job(experience="3-5 years")) is False
    assert is_fresher(_job(experience="No experience listed")) is False


def test_dedupe_handles_city_aliases_whitespace_urls_and_missing_urls():
    jobs = [
        _job(id="1", company="Acme  Labs", title="Data Analyst", city="bangalore", url="HTTPS://X.com/1/"),
        _job(id="2", company="acme labs", title="data  analyst", city="Bengaluru", url="https://x.com/2"),
        _job(id="3", company="Other Co", title="Other Role", city="Pune", url="https://x.com/1?ref=gh&fbclid=123&gclid=456"),
        _job(id="4", company="NoUrl A", title="Role A", city="Pune", url=""),
        _job(id="5", company="NoUrl B", title="Role B", city="Pune", url=""),
    ]
    result = dedupe(jobs)
    assert [j["id"] for j in result] == ["1", "4", "5"]


def test_fresher_feed_filters_before_dedupe_so_senior_never_shadows_fresher():
    senior_first = _job(
        id="SENIOR",
        title="Backend Engineer",
        company="Orbit Retail",
        city="Delhi",
        experience="5+ years",
        posted_on="2026-11-26",
        url="https://jobs.example.com/65",
    )
    fresher_second_same_key = _job(
        id="FRESHER_KEY",
        title="backend engineer",
        company="orbit retail",
        city="New Delhi",
        experience="Fresher",
        posted_on="2026-11-23",
        url="https://jobs.example.com/110",
    )
    senior_by_url = _job(
        id="SENIOR_URL",
        title="Old Title",
        company="Alpha",
        city="Pune",
        experience="3-5 years",
        posted_on="2026-11-20",
        url="https://jobs.example.com/shared",
    )
    fresher_same_url = _job(
        id="FRESHER_URL",
        title="New Title",
        company="Beta",
        city="Mumbai",
        experience="0-1 years",
        posted_on="2026-11-22",
        url="https://jobs.example.com/shared?utm_source=feed",
    )

    result = fresher_feed([senior_first, fresher_second_same_key, senior_by_url, fresher_same_url])
    assert [j["id"] for j in result] == ["FRESHER_KEY", "FRESHER_URL"]
    assert result[0]["city"] == "New Delhi"
    assert fresher_second_same_key["city"] == "New Delhi"
    assert senior_first["city"] == "Delhi"


def test_fresher_feed_normalizes_city_without_mutating_input():
    raw = _job(id="1", city="bangalore", experience="0-2 yrs")
    result = fresher_feed([raw])
    assert result[0]["city"] == "Bengaluru"
    assert raw["city"] == "bangalore"


def test_search_fresher_only_true_and_false():
    jobs = [
        _job(id="1", title="Backend Engineer", city="bangalore", experience="Fresher", posted_on="2026-11-10", url="https://x/1"),
        _job(id="2", title="Senior Backend", city="Bengaluru", experience="5+ years", posted_on="2026-11-20", url="https://x/2"),
        _job(id="3", title="Duplicate Senior", city="bangalore", experience="3-5 years", posted_on="2026-11-25", url="https://x/2?utm_source=x"),
    ]

    fresher_results = search(jobs, fresher_only=True)
    assert [j["id"] for j in fresher_results] == ["1"]

    all_results = search(jobs, fresher_only=False)
    assert [j["id"] for j in all_results] == ["2", "1"]
    assert all(j["city"] == "Bengaluru" for j in all_results)


def test_search_city_filter_uses_aliases_and_ignores_blank():
    jobs = [
        _job(id="1", city="bangalore", posted_on="2026-11-01", url="https://x/1"),
        _job(id="2", city="Delhi", posted_on="2026-11-02", url="https://x/2"),
        _job(id="3", city="Gurgaon", posted_on="2026-11-03", url="https://x/3"),
        _job(id="4", city="Navi Mumbai", posted_on="2026-11-04", url="https://x/4"),
    ]

    assert [j["id"] for j in search(jobs, city="Bengaluru")] == ["1"]
    assert [j["id"] for j in search(jobs, city="new delhi")] == ["2"]
    assert [j["id"] for j in search(jobs, city="Gurugram")] == ["3"]
    assert [j["id"] for j in search(jobs, city="mumbai")] == ["4"]
    assert len(search(jobs, city="   ")) == 4
    assert len(search(jobs, city=None)) == 4


def test_search_role_contains_filter_and_newest_first_sorting():
    jobs = [
        _job(id="1", title="Data Analyst", city="Pune", posted_on="2026-11-05", url="https://x/1"),
        _job(id="2", title="Frontend Developer", city="Pune", posted_on="2026-11-25", url="https://x/2"),
        _job(id="3", title="Senior Data Analyst", city="Pune", posted_on="2026-11-18", url="https://x/3"),
        _job(id="4", title="Marketing Intern", city="Mumbai", posted_on="2026-11-30", url="https://x/4"),
    ]

    analysts = search(jobs, role_contains="  analyst ")
    assert [j["id"] for j in analysts] == ["3", "1"]

    pune_analysts = search(jobs, city="pune", role_contains="ANALYST")
    assert [j["id"] for j in pune_analysts] == ["3", "1"]

    all_sorted = search(jobs)
    assert [j["id"] for j in all_sorted] == ["4", "2", "3", "1"]
    assert search([]) == []


def test_search_on_real_dataset_preserves_fresher_count_and_sort_order():
    jobs = load()
    feed = search(jobs, fresher_only=True)
    assert len(feed) == 176
    assert all(is_fresher(j) for j in feed)
    dates = [j["posted_on"] for j in feed]
    assert dates == sorted(dates, reverse=True)
    raw_aliases = {"bangalore", "Gurgaon", "Delhi", "Navi Mumbai", "PUNE"}
    assert all(j["city"] not in raw_aliases for j in feed)

    blr_backend = search(jobs, city="bangalore", role_contains="backend")
    assert len(blr_backend) > 0
    assert all(j["city"] == "Bengaluru" and "backend" in j["title"].lower() for j in blr_backend)
    assert [j["posted_on"] for j in blr_backend] == sorted(
        [j["posted_on"] for j in blr_backend], reverse=True
    )
