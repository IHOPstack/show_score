from fastapi import APIRouter, HTTPException
import json

router = APIRouter(
    prefix="/showSegments",
    tags=["showSegments"],
)


@router.get("/{showSegment_id}/score")
def get_showSegment_score_by_id(showSegment_id: str):
    """Get the average score for a specific show segment"""
    data_dir = "show_score/data"
    scores_file = f"{data_dir}/scores.json"
    show_segments_file = f"{data_dir}/showSegments.json"
    scorecards_file = f"{data_dir}/scorecards.json"

    # Load data
    with open(scores_file, "r") as f:
        scores = json.load(f)

    with open(scorecards_file, "r") as f:
        scorecards = json.load(f)

    with open(show_segments_file, "r") as f:
        show_segments = json.load(f)

    # Find the show segment
    show_segment = next(
        (ss for ss in show_segments if ss["id"] == showSegment_id), None
    )

    if not show_segment:
        raise HTTPException(
            status_code=404, detail=f"Show segment with ID {showSegment_id} not found"
        )

    # Get the show and segment IDs
    show_id = show_segment["showId"]
    segment_id = f"{show_segment['showId']}-{show_segment['segmentId']}"

    # Get scorecards for this show
    scorecard_ids = [sc["id"] for sc in scorecards if sc["showId"] == show_id]

    # Get scores for this segment
    segment_scores = [
        s["score"]
        for s in scores
        if s["segmentId"] == segment_id and s["scorecardId"] in scorecard_ids
    ]

    if not segment_scores:
        raise HTTPException(
            status_code=404, detail=f"No scores found for segment with ID {segment_id}"
        )

    # Calculate average score
    average_score = round(sum(segment_scores) / len(segment_scores), 2)

    return {
        "score": average_score,
    }
