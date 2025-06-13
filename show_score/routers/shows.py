from fastapi import APIRouter, HTTPException
from show_score.database.database import Database
from show_score.database.models import Show, Score, Segment

router = APIRouter(
    prefix="/shows",
    tags=["shows"],
)

db = Database()

##############################
#####       CREATE       #####
##############################



##############################
#####        READ        #####
##############################

@router.get("/{show_name}")
def get_show_by_name(show_name: str):
    """Get a show by its name"""
    show = db.get_show_by_name(show_name)
    if not show:
        raise HTTPException(
            status_code=404, detail=f"Show with name '{show_name}' not found"
        )
    return show.dict()


@router.get("/{show_id}/segments/scores")
def get_segment_scores_by_showId(show_id: str):
    """Get average scores for all segments in a show"""
    # Get scorecards for the show
    scorecards = db.get_scorecards_by_show(show_id)
    if not scorecards:
        raise HTTPException(
            status_code=404, detail=f"No scorecards found for show {show_id}"
        )

    scorecard_ids = [sc.id for sc in scorecards]

    # Get all scores
    all_scores = db._get_all("scores", Score)
    show_scores = [s for s in all_scores if s.scorecardId in scorecard_ids]

    # Get all segments
    segments = db._get_all("segments", Segment)

    # Group scores by segment ID
    segment_scores = {}
    for score in show_scores:
        segment_id = score.segmentId
        if segment_id not in segment_scores:
            segment_scores[segment_id] = []
        segment_scores[segment_id].append(score.score)

    # Calculate average score for each segment
    segment_averages = {}
    for segment_id, scores_list in segment_scores.items():
        # Find segment title
        segment = next((s for s in segments if s.id == segment_id), None)
        segment_title = segment.Title if segment else segment_id
        avg = round(sum(scores_list) / len(scores_list), 2) if scores_list else 0
        segment_averages[segment_title] = avg

    return segment_averages


@router.get("/{show_id}/score")
def get_show_score(show_id: str):
    """Get the average score for an entire show"""
    # Get scorecards for the show
    scorecards = db.get_scorecards_by_show(show_id)
    if not scorecards:
        raise HTTPException(
            status_code=404, detail=f"No scorecards found for show {show_id}"
        )

    scorecard_ids = [sc.id for sc in scorecards]

    # Get all scores
    all_scores = db._get_all("scores", Score)
    show_scores = [s for s in all_scores if s.scorecardId in scorecard_ids]

    # Group scores by segment ID
    segment_scores = {}
    for score in show_scores:
        segment_id = score.segmentId
        if segment_id not in segment_scores:
            segment_scores[segment_id] = []
        segment_scores[segment_id].append(score.score)

    # Calculate average score for each segment
    segment_averages = [
        sum(scores_list) / len(scores_list)
        for scores_list in segment_scores.values()
        if scores_list
    ]

    # Calculate overall show average (each segment weighted equally)
    if segment_averages:
        show_average = round(sum(segment_averages) / len(segment_averages), 1)
        return {"score": float(show_average)}
    else:
        return {"score": 0.0}

##############################
#####       UPDATE       #####
##############################



##############################
#####       DELETE       #####
##############################
