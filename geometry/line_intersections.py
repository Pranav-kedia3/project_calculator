try:
    from shapely.geometry import LineString
    SHAPELY_AVAILABLE = True
except ImportError:
    LineString = None
    SHAPELY_AVAILABLE = False

def get_horizontal_line_segment(inner_poly, y_coord: float, min_x: float, max_x: float) -> tuple[float, float]:
    """Return the start_x and end_x of the intersection of a horizontal line with the polygon."""
    if not SHAPELY_AVAILABLE:
        return 0.0, 0.0
    line = LineString([(min_x - 1000, y_coord), (max_x + 1000, y_coord)])
    intersection = inner_poly.intersection(line)
    if intersection.is_empty:
        return 0.0, 0.0
    if intersection.geom_type == 'LineString':
        coords = list(intersection.coords)
        return min(coords[0][0], coords[1][0]), max(coords[0][0], coords[1][0])
    elif intersection.geom_type == 'MultiLineString':
        # Just take the bounding box of the intersection for simplicity
        bounds = intersection.bounds
        return bounds[0], bounds[2]
    return 0.0, 0.0

def get_vertical_line_segment(inner_poly, x_coord: float, min_y: float, max_y: float) -> tuple[float, float]:
    """Return the start_y and end_y of the intersection of a vertical line with the polygon."""
    if not SHAPELY_AVAILABLE:
        return 0.0, 0.0
    line = LineString([(x_coord, min_y - 1000), (x_coord, max_y + 1000)])
    intersection = inner_poly.intersection(line)
    if intersection.is_empty:
        return 0.0, 0.0
    if intersection.geom_type == 'LineString':
        coords = list(intersection.coords)
        return min(coords[0][1], coords[1][1]), max(coords[0][1], coords[1][1])
    elif intersection.geom_type == 'MultiLineString':
        bounds = intersection.bounds
        return bounds[1], bounds[3]
    return 0.0, 0.0
