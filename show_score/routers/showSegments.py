from fastapi import APIRouter, HTTPException
from show_score.database.database import Database
from show_score.database.models import ShowSegment, Score

router = APIRouter(
    prefix="/showSegments",
    tags=["showSegments"],
)

db = Database()

##############################
#####       CREATE       #####
##############################



##############################
#####        READ        #####
##############################

@router.get("/{showSegment_id}/score")
def get_showSegment_score_by_id(showSegment_id: str):
    """Get the average score for a specific show segment"""
    # Get the show segment
    show_segments = db._get_all("show_segments", ShowSegment)
    show_segment = next((ss for ss in show_segments if ss.id == showSegment_id), None)

    if not show_segment:
        raise HTTPException(
            status_code=404, detail=f"Show segment with ID {showSegment_id} not found"
        )

    show_id = show_segment.showId
    segment_id = show_segment.segmentId

    # Get scorecards for this show
    scorecards = db.get_scorecards_by_show(show_id)
    scorecard_ids = [sc.id for sc in scorecards]

    # Get scores for this segment
    all_scores = db._get_all("scores", Score)
    segment_scores = [
        s.score
        for s in all_scores
        if s.segmentId == segment_id and s.scorecardId in scorecard_ids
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

##############################
#####       UPDATE       #####
##############################



##############################
#####       DELETE       #####
##############################
