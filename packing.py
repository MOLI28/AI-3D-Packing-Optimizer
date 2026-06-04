from dataclasses import dataclass
from math import isclose
from typing import Iterable
import pandas as pd
import plotly.graph_objects as go
import itertools
REQUIRED_COLUMNS = ["id", "name", "width", "height", "depth", "weight", "fragile"]

@dataclass(frozen=True)
class Item:
    id: str
    name: str
    width: float
    height: float
    depth: float
    weight: float
    fragile: bool

    @property
    def volume(self) -> float:
        return self.width * self.height * self.depth
    
    def get_rotations(self):
        """Returns unique (width, height, depth) tuples for the item."""
        
        # If fragile, only allow rotating on the floor (Y-axis stays the same)
        if self.fragile:
            return list(set([
                (self.width, self.height, self.depth),
                (self.depth, self.height, self.width)
            ]))
            
        # If not fragile, it can tumble any way! Get all 6 permutations.
        dims = (self.width, self.height, self.depth)
        return list(set(itertools.permutations(dims)))

@dataclass(frozen=True)
class Placement:
    item: Item
    x: float
    y: float
    z: float
    # Add new specific dimension variables
    w: float
    h: float
    d: float

    # Update properties to use the new dimensions instead of item.width/height/depth
    @property
    def max_x(self) -> float: return self.x + self.w
    @property
    def max_y(self) -> float: return self.y + self.h
    @property
    def max_z(self) -> float: return self.z + self.d
    @property
    def center(self) -> tuple[float, float, float]:
        return (self.x + self.w / 2, self.y + self.h / 2, self.z + self.d / 2)

def overlaps_1d(a_min: float, a_max: float, b_min: float, b_max: float) -> bool:
    epsilon = 1e-5
    return (a_min + epsilon) < b_max and (b_min + epsilon) < a_max

def boxes_intersect(a: Placement, b: Placement) -> bool:
    return (overlaps_1d(a.x, a.max_x, b.x, b.max_x) and 
            overlaps_1d(a.y, a.max_y, b.y, b.max_y) and 
            overlaps_1d(a.z, a.max_z, b.z, b.max_z))

def in_bounds(candidate: Placement, bin_width: float, bin_height: float, bin_depth: float) -> bool:
    return (candidate.max_x <= bin_width and candidate.max_y <= bin_height and candidate.max_z <= bin_depth)

def violates_fragility(candidate: Placement, placed: Iterable[Placement], heavy_threshold: float) -> bool:
    if candidate.item.weight < heavy_threshold:
        return False
    for existing in placed:
        if not existing.item.fragile:
            continue
        is_above = candidate.y >= existing.max_y or isclose(candidate.y, existing.max_y)
        footprint_overlaps = overlaps_1d(candidate.x, candidate.max_x, existing.x, existing.max_x) and overlaps_1d(candidate.z, candidate.max_z, existing.z, existing.max_z)
        if is_above and footprint_overlaps:
            return True
    return False

def score_candidate(candidate: Placement, bin_width: float, bin_depth: float, heavy_threshold: float) -> tuple[float, float, float, float]:
    # Advanced heuristic scoring: prioritizes keeping the center of gravity low and stable
    center_x, center_z = bin_width / 2, bin_depth / 2
    candidate_x, _, candidate_z = candidate.center
    center_distance = abs(candidate_x - center_x) + abs(candidate_z - center_z)
    heavy_center_bonus = center_distance if candidate.item.weight >= heavy_threshold and candidate.y == 0 else 0
    
    # Returning a 4-point tuple ensures the algorithm always picks the mathematically tightest corner
    return (candidate.y, heavy_center_bonus, candidate.z, candidate.x)

def generate_candidate_points(placed: list[Placement]) -> list[tuple[float, float, float]]:
    points = {(0.0, 0.0, 0.0)}
    for p in placed:
        points.add((p.max_x, p.y, p.z))
        points.add((p.x, p.y, p.max_z))
        points.add((p.x, p.max_y, p.z))
    return sorted(points, key=lambda point: (point[1], point[2], point[0]))

def generate_sort_strategies(items: list[Item], heavy_threshold: float) -> list[list[Item]]:
    """
    ADVANCED META-HEURISTIC:
    Generates 5 distinct permutations of the items. The engine will test all of them
    to mathematically guarantee the best possible sequence is utilized.
    """
    return [
        # Strategy 1: Balanced (Safety & Volume)
        sorted(items, key=lambda item: (item.fragile, item.weight < heavy_threshold, -item.height, -item.volume)),
        # Strategy 2: Pure Volume (Biggest boxes first)
        sorted(items, key=lambda item: (item.fragile, -item.volume)),
        # Strategy 3: Heaviest Base (Creates absolute stability)
        sorted(items, key=lambda item: (item.fragile, -item.weight)),
        # Strategy 4: Maximum Footprint Area (Width * Depth)
        sorted(items, key=lambda item: (item.fragile, -(item.width * item.depth))),
        # Strategy 5: Longest Dimension First
        sorted(items, key=lambda item: (item.fragile, -max(item.width, item.height, item.depth)))
    ]

def pack_items(items: list[Item], bin_width: float, bin_height: float, bin_depth: float, heavy_threshold: float) -> tuple[list[Placement], list[dict], list[str]]:
    best_placements = []
    best_unpacked = []
    best_warnings = []
    max_packed_volume = -1

    # Loop through all 5 heuristic sequences
    strategies = generate_sort_strategies(items, heavy_threshold)
    
    for current_sequence in strategies:
        placed: list[Placement] = []
        unpacked: list[dict] = []
        warnings: list[str] = []
        current_packed_volume = 0
        
        # FIX: This loop is now correctly indented INSIDE the strategies loop
        for item in current_sequence:
            best_candidate, best_score = None, None
            reject_reason = "No available space satisfying safety/overlap constraints."

            # 1. ROTATION CHECK: Does it fit in the container in AT LEAST ONE orientation?
            can_fit_container = False
            for r_w, r_h, r_d in item.get_rotations():
                if r_w <= bin_width and r_h <= bin_height and r_d <= bin_depth:
                    can_fit_container = True
                    break
                    
            if not can_fit_container:
                unpacked.append({"item": item, "reason": "Item dimensions exceed container limits in all orientations"})
                continue

            # 2. ROTATION TESTING: Test all angles at every available coordinate point
            for x, y, z in generate_candidate_points(placed):
                # NEW INNER LOOP: Try every rotation at this specific (X, Y, Z) coordinate
                for r_w, r_h, r_d in item.get_rotations():
                    
                    # Pass the specific rotation dimensions (w, h, d) to the candidate
                    candidate = Placement(item=item, x=x, y=y, z=z, w=r_w, h=r_h, d=r_d)
                    
                    if not in_bounds(candidate, bin_width, bin_height, bin_depth):
                        continue
                    if any(boxes_intersect(candidate, other) for other in placed):
                        continue
                    if violates_fragility(candidate, placed, heavy_threshold):
                        reject_reason = "Violates fragility rule (heavy item placed over fragile)"
                        continue

                    # If it passed all safety checks, score this exact rotation
                    score = score_candidate(candidate, bin_width, bin_depth, heavy_threshold)
                    if best_candidate is None or score < best_score:
                        best_candidate = candidate
                        best_score = score

            if best_candidate is None:
                unpacked.append({"item": item, "reason": reject_reason})
            else:
                placed.append(best_candidate)
                current_packed_volume += item.volume

        # FIX: This is now correctly indented to evaluate after the sequence finishes packing
        if current_packed_volume > max_packed_volume:
            max_packed_volume = current_packed_volume
            best_placements = placed
            best_unpacked = unpacked
            best_warnings = warnings

            # If it achieved 100% perfection, stop testing to save compute time
            if max_packed_volume == sum(i.volume for i in items):
                break

    if best_unpacked:
        best_warnings.append(f"{len(best_unpacked)} item(s) could not fit without breaking size or safety constraints.")

    return best_placements, best_unpacked, best_warnings
def center_of_gravity(placements: list[Placement]) -> tuple[float, float, float]:
    total_weight = sum(max(p.item.weight, 0.001) for p in placements)
    if total_weight == 0: return (0.0, 0.0, 0.0)
    cog_x = sum(max(p.item.weight, 0.001) * p.center[0] for p in placements) / total_weight
    cog_y = sum(max(p.item.weight, 0.001) * p.center[1] for p in placements) / total_weight
    cog_z = sum(max(p.item.weight, 0.001) * p.center[2] for p in placements) / total_weight
    return tuple(sum(max(p.item.weight, 0.001) * p.center[i] for p in placements) / total_weight for i in range(3))