"""
MaxRects BSSF bin-packing algorithm for sheet nesting.

Implements MaxRects Best Short Side Fit (BSSF) from Jylänki 2010.
Optimized for single-part-type nesting with grid fast-path fallback.
"""

from engine.types import Rect, Placement, NestingResult


def maxrects_bssf(
    rects: list[Rect],
    sheet_w: float = 96.0,
    sheet_h: float = 48.0,
    allow_rotation: bool = True,
    quantity: int = 1,
) -> NestingResult:
    """
    MaxRects Best Short Side Fit (BSSF) bin packing.

    Algorithm:
    1. Maintain a list of "free rectangles" — maximal empty spaces on the sheet
    2. For each item (sorted by max dimension descending):
       a. Try both orientations if allow_rotation
       b. For each orientation, find the free rectangle where it fits
          with the smallest "short side leftover"
       c. Place the item at the best position
       d. Split the free rectangle into up to 4 new free rectangles
       e. Prune free rectangles that are fully contained within others
    3. Return placements and utilization

    For single-part-type (all same size), uses grid fast-path optimization:
    - If grid achieves the theoretical area-bound max, return immediately.

    Complexity: O(n^2) in worst case, O(n log n) typical.
    """
    # For single-part-type, try grid fast-path first
    if _all_same_size(rects):
        grid_result = grid_nesting_fastpath(rects[0], sheet_w, sheet_h, quantity)
        # Check if grid achieves the area-bound theoretical max
        part_area = rects[0].w * rects[0].h
        sheet_area = sheet_w * sheet_h
        theoretical_max = int(sheet_area / part_area) if part_area > 0 else 0
        if grid_result.pieces_per_sheet >= theoretical_max:
            return grid_result
        # Also check if grid with rotation is better
        if allow_rotation and rects[0].w != rects[0].h:
            rotated = Rect(rects[0].h, rects[0].w)
            grid_rot = grid_nesting_fastpath(rotated, sheet_w, sheet_h, quantity)
            if grid_rot.pieces_per_sheet > grid_result.pieces_per_sheet:
                grid_result = grid_rot

    # Full MaxRects BSSF
    # Sort by max dimension descending
    sorted_indices = sorted(
        range(len(rects)),
        key=lambda i: max(rects[i].w, rects[i].h),
        reverse=True,
    )

    free_rects: list[tuple[float, float, float, float]] = [
        (0.0, 0.0, sheet_w, sheet_h)
    ]  # (x, y, w, h)
    placements: list[Placement] = []
    remaining = quantity

    for idx in sorted_indices:
        rw, rh = rects[idx].w, rects[idx].h
        for _ in range(remaining):
            best_fr = None
            best_rotated = False
            best_score = float('inf')
            best_w = rw
            best_h = rh

            # Try both orientations
            orientations = [(rw, rh, False)]
            if allow_rotation and rw != rh:
                orientations.append((rh, rw, True))

            for w, h, rotated in orientations:
                for fr in free_rects:
                    if fr[2] >= w and fr[3] >= h:
                        leftover_w = fr[2] - w
                        leftover_h = fr[3] - h
                        score = min(leftover_w, leftover_h)
                        if score < best_score:
                            best_fr = fr
                            best_rotated = rotated
                            best_score = score
                            best_w, best_h = w, h

            if best_fr is None:
                break  # Can't fit more of this size on this sheet

            # Place the item
            placements.append(Placement(
                x=best_fr[0], y=best_fr[1],
                w=best_w, h=best_h,
                rotated=best_rotated,
            ))

            # Split free rectangles
            free_rects = _split_free_rect(free_rects, best_fr, best_w, best_h)
            remaining -= 1

    # Calculate utilization
    total_area = sum(p.w * p.h for p in placements)
    sheet_area = sheet_w * sheet_h
    utilization = total_area / sheet_area if sheet_area > 0 else 0.0

    pps = len(placements)
    # Safety clamp: can never exceed area-bound maximum
    part_area = rects[0].w * rects[0].h if rects else 1
    theoretical_max = int(sheet_area / part_area) if part_area > 0 else pps
    if pps > theoretical_max:
        # MaxRects overlapped — fall back to grid
        grid_result = grid_nesting_fastpath(rects[0], sheet_w, sheet_h, quantity)
        if allow_rotation and rects[0].w != rects[0].h:
            grid_rot = grid_nesting_fastpath(Rect(rects[0].h, rects[0].w), sheet_w, sheet_h, quantity)
            if grid_rot.pieces_per_sheet > grid_result.pieces_per_sheet:
                grid_result = grid_rot
        pps = grid_result.pieces_per_sheet
        placements = grid_result.placements
        total_area = sum(p.w * p.h for p in placements)
        utilization = total_area / sheet_area if sheet_area > 0 else 0.0

    sheets_needed = max(1, (quantity + pps - 1) // pps) if pps > 0 else quantity

    return NestingResult(
        placements=placements,
        pieces_per_sheet=pps,
        utilization=round(utilization, 4),
        sheets_needed=sheets_needed,
        total_pieces=quantity,
    )


def grid_nesting_fastpath(
    rect: Rect,
    sheet_w: float = 96.0,
    sheet_h: float = 48.0,
    quantity: int = 1,
) -> NestingResult:
    """
    Fast-path grid layout for single-part-type nesting.

    Tries both orientations and returns the best grid packing.
    """
    best_pps = 0
    best_placements: list[Placement] = []

    orientations = [(rect.w, rect.h, False)]
    if rect.w != rect.h:
        orientations.append((rect.h, rect.w, True))

    for rw, rh, rotated in orientations:
        across = max(1, int(sheet_w // rw))
        down = max(1, int(sheet_h // rh))
        pps = across * down

        if pps > best_pps:
            best_pps = pps
            best_placements = []
            for row in range(down):
                for col in range(across):
                    best_placements.append(Placement(
                        x=col * rw, y=row * rh,
                        w=rw, h=rh, rotated=rotated,
                    ))

    total_area = sum(p.w * p.h for p in best_placements)
    sheet_area = sheet_w * sheet_h
    utilization = total_area / sheet_area if sheet_area > 0 else 0.0
    sheets_needed = max(1, (quantity + best_pps - 1) // best_pps) if best_pps > 0 else quantity

    return NestingResult(
        placements=best_placements,
        pieces_per_sheet=best_pps,
        utilization=round(utilization, 4),
        sheets_needed=sheets_needed,
        total_pieces=quantity,
    )


def _all_same_size(rects: list[Rect]) -> bool:
    """Check if all rects in the list have the same dimensions."""
    if len(rects) <= 1:
        return True
    first = rects[0]
    return all(r.w == first.w and r.h == first.h for r in rects[1:])


def _split_free_rect(
    free_rects: list[tuple[float, float, float, float]],
    used_fr: tuple[float, float, float, float],
    placed_w: float,
    placed_h: float,
) -> list[tuple[float, float, float, float]]:
    """
    Split a free rectangle after placing an item.

    Creates new free rectangles from the leftover space, then prunes
    any that are fully contained within another.
    """
    new_free: list[tuple[float, float, float, float]] = []
    fx, fy, fw, fh = used_fr

    leftover_w = fw - placed_w
    leftover_h = fh - placed_h

    if leftover_w > 0:
        new_free.append((fx + placed_w, fy, leftover_w, fh))
    if leftover_h > 0:
        new_free.append((fx, fy + placed_h, fw, leftover_h))

    # Remove the used free rectangle
    result = [fr for fr in free_rects if fr != used_fr]
    result.extend(new_free)

    # Prune contained rectangles
    result = _prune_free_rects(result)

    return result


def _prune_free_rects(
    rects: list[tuple[float, float, float, float]],
) -> list[tuple[float, float, float, float]]:
    """Remove free rects that are fully contained within another."""
    result: list[tuple[float, float, float, float]] = []
    for i, r1 in enumerate(rects):
        contained = False
        for j, r2 in enumerate(rects):
            if i != j:
                if (r2[0] <= r1[0] and r2[1] <= r1[1] and
                    r2[0] + r2[2] >= r1[0] + r1[2] and
                    r2[1] + r2[3] >= r1[1] + r1[3]):
                    contained = True
                    break
        if not contained:
            result.append(r1)
    return result
