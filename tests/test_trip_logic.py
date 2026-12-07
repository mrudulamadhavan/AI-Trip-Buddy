"""Tests for the deterministic core: the database and the cost tool the LLM is forced to use."""
import json

import pytest
import trip_mcp_server as s


def cost(place, people, nights, budget=None):
    r = s.db_lookup(place)
    return s.compute_trip_cost(r["travel_cost_per_person"], r["room_price_per_night"],
                               r["daily_spend_per_person"], people, nights, budget)


def test_goa_four_friends_matches_lesson_answer_key():
    c = cost("Goa", 4, 3, 12000)
    assert c["total_per_person"] == 11800
    assert c["rooms_needed"] == 2
    assert c["within_budget"] is True and c["money_left_per_person"] == 200


def test_odd_group_still_needs_rounded_up_rooms():
    c = cost("Manali", 3, 4, 20000)          # 3 friends -> 2 rooms
    assert c["rooms_needed"] == 2
    assert c["total_per_person"] == 20866.67
    assert c["within_budget"] is False and c["money_left_per_person"] == -866.67


def test_budget_is_optional():
    assert "within_budget" not in cost("Hampi", 2, 2)


@pytest.mark.parametrize("name", ["goa", "GOA", "Goa", "pondicherry", "PONDY"])
def test_lookup_is_case_insensitive_and_accepts_id_or_name(name):
    assert s.db_lookup(name)["place_id"] in {"GOA", "PONDY"}


def test_unknown_place_returns_error_not_exception():
    assert "error" in s.db_lookup("Paris")


def test_database_shape():
    places = s.list_destinations()
    assert len(places) == 10
    assert {p["trip_type"] for p in places} == {"Beach", "Hills", "Heritage", "Adventure"}


def test_resources_return_valid_json():
    assert len(json.loads(s.destinations_resource())) == 10
    assert json.loads(s.place_resource("HAMPI"))["name"] == "Hampi"
    assert "error" in json.loads(s.place_resource("NOPE"))


def test_plan_trip_prompt_mentions_all_inputs():
    text = s.plan_trip("Goa", "4", "3", "12000")
    assert all(x in text for x in ("4", "Goa", "3", "12000"))
