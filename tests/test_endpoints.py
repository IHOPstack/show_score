from fastapi.testclient import TestClient
from show_score.main import app

client = TestClient(app)


def test_submit_scorecard_persisted():
    response = client.post("/scorecards/submit", headers={"X-Token": "Hellow"})
    assert response.status_code == 422


def test_submit_multiple_scorecards_persisted():
    response = client.post("/scorecards/submit-batch")
    assert response.status_code == 200


def test_get_show_by_name():
    response = client.get("/shows/Premiere")
    assert response.status_code == 200
    assert response.json() == {
        "id": "0001",
        "name": "Premiere",
        "date": "2023-10-15T14:00:00",
        "theme": "first day of school",
        "host": "0001",
    }


def test_show_not_found():
    response = client.get("/shows/4400")
    assert response.status_code == 404


def test_show_segment_scores():
    response_one = client.get("/shows/0001/segments/scores")
    expected_data_one = {
        "Streaming 750: Streamer Dad": 2.00,
        "Psychology 461: Family Freud": 2.00,
        "Mixology 151: Fake ALCHemy": 0.00,
        "Film 60: Kindergarten Godfather": 0.00,
        "Divination 330: Cootie Catcher": 0.00,
        "Chiropractic 345: The Sounds of Pop": 0.00,
        "Communication 105: Dinner Date": 2.00,
        "Vanity 101: Funny University Talk Back": 2.00,
        "Magic 20: The Wizard and Pee (THE SILLY GOOSE PRANK)": 0.00,
        "Acting 780: Celebrity impressions": 0.00,
        "Musicology 190: totally normal musical chairs": 1.00,
        "Existentialism 80: Assisted Clowning": 1.00,
        "Investigation 876: Beanboozled, A Knives Out Mystery)": 2.00,
        "Customer Service 305: Nosferatu's Call": 0.00,
    }
    assert response_one.status_code == 200
    assert response_one.json() == expected_data_one

    response_two = client.get("/shows/0002/segments/scores")
    expected_data_two = {
        "Streaming 750: Streamer Dad": 1.67,
        "Japanese 350: Anime Sub v. Dub": 1.50,
        "Psychology 461: Family Freud": 1.00,
        "Mixology 151: Fake ALCHemy": 1.00,
        "Religion 205: Curse of The Jacket Man": 0.50,
        "History 564: Baby Showered": 0.50,
        "Film 60: Kindergarten Godfather": 1.00,
        "Divination 330: Cootie Catcher": 1.00,
        "Chiropractic 345: The Sounds of Pop": 1.00,
        "Communication 105: Dinner Date": 1.00,
    }

    assert response_two.status_code == 200

    assert response_two.json() == expected_data_two


def test_singular_show_segment_score():
    response = client.get("/showSegments/0002-01-03/score")
    assert response.status_code == 200

    streamer_dad_score = 1.67
    assert response.json() == {"score": streamer_dad_score}


def test_show_final_score():
    response = client.get("/shows/0002/score")
    assert response.status_code == 200

    average_score = 1.0
    assert response.json() == {"score": average_score}


def test_best_practices_file_structure():
    from show_score.routers.shows import (
        get_show_by_name,
        get_segment_scores_by_showId,
        get_show_score,
    )
    from show_score.routers.showSegments import get_showSegment_score_by_id
