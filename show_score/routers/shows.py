from fastapi import APIRouter, HTTPException
import json
import os

router = APIRouter(
    prefix="/shows",
    tags=["shows"],
)


@router.get("/{show_name}")
def get_show_by_name(show_name: str):
    """Get a show by its name"""
    # Load shows data
    data_dir = "show_score/data"
    shows_file = f"{data_dir}/shows.json"

    if not os.path.exists(shows_file):
        raise HTTPException(status_code=404, detail="Shows data not found")

    with open(shows_file, "r") as f:
        shows = json.load(f)

    show = next((show for show in shows if show["name"] == show_name), None)

    if not show:
        raise HTTPException(
            status_code=404, detail=f"Show with name '{show_name}' not found"
        )

    # Return the first matching show
    return show


@router.get("/{show_id}/segments/scores")
def get_segment_scores_by_showId(show_id: str):
    """Get average scores for all segments in a show"""
    data_dir = "show_score/data"
    scores_file = f"{data_dir}/scores.json"
    segments_file = f"{data_dir}/segments.json"
    scorecards_file = f"{data_dir}/scorecards.json"

    # Load data
    with open(scores_file, "r") as f:
        scores = json.load(f)

    with open(segments_file, "r") as f:
        segments = json.load(f)

    with open(scorecards_file, "r") as f:
        scorecards = json.load(f)

    # Get scorecards for this show
    show_scorecard_ids = [sc["id"] for sc in scorecards if sc["showId"] == show_id]

    if not show_scorecard_ids:
        raise HTTPException(
            status_code=404, detail=f"No scorecards found for show {show_id}"
        )

    # Get scores from filtered scorecards
    show_scores = [s for s in scores if s["scorecardId"] in show_scorecard_ids]

    # Group scores by segment ID
    segment_scores = {}
    for score in show_scores:
        segment_id = score["segmentId"]
        if segment_id not in segment_scores:
            segment_scores[segment_id] = []
        segment_scores[segment_id].append(score["score"])

    # Calculate average score for each segment
    segment_averages = {}
    for segment_id, scores in segment_scores.items():
        # Find segment title
        segment_title = next(
            (s["Title"] for s in segments if s["id"] == segment_id), segment_id
        )
        segment_averages[segment_title] = round(sum(scores) / len(scores), 2)

    return segment_averages


@router.get("/{show_id}/score")
def get_show_score(show_id: str):
    """Get the average score for an entire show"""
    data_dir = "show_score/data"
    scores_file = f"{data_dir}/scores.json"
    scorecards_file = f"{data_dir}/scorecards.json"

    # Load data
    with open(scores_file, "r") as f:
        scores = json.load(f)

    with open(scorecards_file, "r") as f:
        scorecards = json.load(f)

    # Get scorecards for this show
    show_scorecard_ids = [sc["id"] for sc in scorecards if sc["showId"] == show_id]

    if not show_scorecard_ids:
        raise HTTPException(
            status_code=404, detail=f"No scorecards found for show {show_id}"
        )

    # Filter scores by scorecard IDs
    show_scores = [s for s in scores if s["scorecardId"] in show_scorecard_ids]

    # Group scores by segment ID
    segment_scores = {}
    for score in show_scores:
        segment_id = score["segmentId"]
        if segment_id not in segment_scores:
            segment_scores[segment_id] = []
        segment_scores[segment_id].append(score["score"])

    # Calculate average score for each segment
    segment_averages = [
        sum(scores_list) / len(scores_list) for scores_list in segment_scores.values()
    ]

    # Calculate overall show average (each segment weighted equally)
    if segment_averages:
        show_average = round(sum(segment_averages) / len(segment_averages), 1)
        return {"score": show_average}
    else:
        return {"score": 0.0}
