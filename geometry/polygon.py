try:
    from shapely.geometry import Polygon, LineString
    SHAPELY_AVAILABLE = True
except ImportError:
    Polygon = None
    LineString = None
    SHAPELY_AVAILABLE = False

def calculate_polygon_area(vertices: list[tuple[float, float]]) -> float:
    """Calculate area of a polygon using the shoelace formula."""
    if len(vertices) < 3:
        return 0.0
    n = len(vertices)
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += vertices[i][0] * vertices[j][1]
        area -= vertices[j][0] * vertices[i][1]
    return abs(area) / 2.0

def calculate_polygon_perimeter(vertices: list[tuple[float, float]]) -> float:
    """Calculate the perimeter of a polygon."""
    if len(vertices) < 3:
        return 0.0
    n = len(vertices)
    perimeter = 0.0
    for i in range(n):
        j = (i + 1) % n
        dx = vertices[j][0] - vertices[i][0]
        dy = vertices[j][1] - vertices[i][1]
        perimeter += (dx**2 + dy**2)**0.5
    return perimeter

def validate_polygon(vertices: list[tuple[float, float]]) -> tuple[bool, str]:
    """Validate that the polygon has at least 3 unique vertices and does not self-intersect."""
    if len(vertices) < 3:
        return False, "Polygon must have at least 3 vertices."
    
    # Check for duplicate consecutive vertices
    for i in range(len(vertices)):
        j = (i + 1) % len(vertices)
        if vertices[i] == vertices[j]:
            return False, f"Duplicate consecutive vertices found at index {i} and {j}."
            
    if SHAPELY_AVAILABLE:
        try:
            poly = Polygon(vertices)
            if not poly.is_valid:
                return False, "Polygon is invalid (likely self-intersecting). Check coordinate order."
        except Exception as e:
            return False, f"Shapely validation error: {e}"
            
    return True, "Valid"

def create_inner_polygon(outer_poly, side_cover_mm: float) -> tuple[any, str]:
    """Create an inner polygon offset by the side cover."""
    if not SHAPELY_AVAILABLE:
        return None, "Shapely not available."
    try:
        # Buffer with negative distance shrinks the polygon
        inner_poly = outer_poly.buffer(-side_cover_mm, join_style=2) # MITRE join
        if inner_poly.is_empty:
            return None, "Side cover is too large, resulting in an empty inner polygon."
        if inner_poly.geom_type == 'MultiPolygon':
            return None, "Side cover results in a split/MultiPolygon. Check geometry."
        return inner_poly, ""
    except Exception as e:
        return None, f"Error creating inner polygon: {e}"
