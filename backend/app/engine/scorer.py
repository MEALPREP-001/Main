"""How desirable it is to add one meal to a partly built week."""

PROTEIN_WEIGHT = 100.0  # points for reaching the weekly protein target
OVERLAP_POINTS = 0.5  # per perishable already in the cart
MAX_OVERLAP_POINTS = 1.5
BATCH_POINTS = 1.0  # carrying batter/curry over saves cooking time
VEGGIE_POINTS = 1.0
REPEAT_PENALTY = 3.0


def score_addition(
    protein_added: float,
    protein_so_far: float,
    weekly_protein_target: float,
    shared_perishables: int,
    has_veggie: bool,
    is_repeat: bool = False,
    is_batch: bool = False,
) -> float:
    """Protein past the target earns nothing, so spare budget isn't spent chasing it."""
    before = min(protein_so_far, weekly_protein_target)
    after = min(protein_so_far + protein_added, weekly_protein_target)
    score = PROTEIN_WEIGHT * (after - before) / weekly_protein_target
    score += min(OVERLAP_POINTS * shared_perishables, MAX_OVERLAP_POINTS)
    if has_veggie:
        score += VEGGIE_POINTS
    if is_batch:
        score += BATCH_POINTS
    if is_repeat:
        score -= REPEAT_PENALTY
    return score
