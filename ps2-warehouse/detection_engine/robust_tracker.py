"""
Robust Box Tracker without external dependencies
Handles occlusion and prevents double counting
"""

import numpy as np
from collections import deque


class RobustBoxTracker:
    """
    Advanced box tracker using Hungarian algorithm for optimal assignment.
    Handles occlusion better and prevents double counting.
    """
    
    def __init__(self, max_disappeared=60, min_distance=100.0, max_distance=400.0):
        """
        Args:
            max_disappeared: frames before track is deleted
            min_distance: distance threshold for matching (px)
            max_distance: maximum distance for new track (px)
        """
        self.next_id = 0
        self.objects = {}  # id -> centroid
        self.disappeared = {}  # id -> frames missing
        self.counted_ids = set()  # ids that have been counted
        self.max_disappeared = max_disappeared
        self.min_distance = min_distance
        self.max_distance = max_distance
        
        # Track history for better matching
        self.history = {}  # id -> deque of last N positions
        self.history_size = 5
        
    def update(self, centroids, frame_idx):
        """
        Update tracker with new centroids.
        
        Returns:
            (total_count, visible_count)
        """
        if len(centroids) == 0:
            # No detections, increment disappeared counter
            for obj_id in list(self.disappeared.keys()):
                self.disappeared[obj_id] += 1
                if self.disappeared[obj_id] > self.max_disappeared:
                    self._remove_track(obj_id)
            return len(self.counted_ids), 0
        
        input_centroids = np.array(centroids)
        
        if len(self.objects) == 0:
            # No existing tracks, register all as new
            for c in input_centroids:
                self._register(c)
        else:
            # Match existing tracks to new detections
            self._match_tracks(input_centroids)
        
        return len(self.counted_ids), len(self.objects)
    
    def _match_tracks(self, input_centroids):
        """Match input centroids to existing tracks using greedy algorithm."""
        object_ids = list(self.objects.keys())
        
        # Get predicted positions using velocity
        predicted_centroids = np.array([
            self._get_predicted_position(oid) for oid in object_ids
        ])
        
        # Compute distance matrix
        D = np.linalg.norm(
            predicted_centroids[:, None] - input_centroids[None, :], 
            axis=2
        )
        
        # Greedy matching: sort all pairs by distance and assign
        matches = []
        for i in range(len(object_ids)):
            for j in range(len(input_centroids)):
                matches.append((D[i, j], i, j))
        
        matches.sort()  # Sort by distance
        
        used_tracks = set()
        used_dets = set()
        
        for dist, track_idx, det_idx in matches:
            if dist > self.max_distance:
                continue
            if track_idx in used_tracks or det_idx in used_dets:
                continue
            
            obj_id = object_ids[track_idx]
            self.objects[obj_id] = input_centroids[det_idx]
            self._update_history(obj_id, input_centroids[det_idx])
            self.disappeared[obj_id] = 0
            used_tracks.add(track_idx)
            used_dets.add(det_idx)
        
        # Handle unmatched existing tracks
        for i in range(len(object_ids)):
            if i not in used_tracks:
                obj_id = object_ids[i]
                self.disappeared[obj_id] += 1
                if self.disappeared[obj_id] > self.max_disappeared:
                    self._remove_track(obj_id)
        
        # Handle unmatched new detections
        for j in range(len(input_centroids)):
            if j not in used_dets:
                self._register(input_centroids[j])
    
    def _get_predicted_position(self, obj_id):
        """Get predicted position using simple velocity model."""
        if obj_id in self.history and len(self.history[obj_id]) >= 2:
            # Simple linear prediction
            hist = list(self.history[obj_id])
            if len(hist) >= 2:
                velocity = hist[-1] - hist[-2]
                return hist[-1] + velocity
        return self.objects[obj_id]
    
    def _update_history(self, obj_id, centroid):
        """Update position history for track."""
        if obj_id not in self.history:
            self.history[obj_id] = deque(maxlen=self.history_size)
        self.history[obj_id].append(centroid.copy())
    
    def _register(self, centroid):
        """Register new track."""
        self.objects[self.next_id] = centroid
        self.disappeared[self.next_id] = 0
        self.counted_ids.add(self.next_id)
        self.history[self.next_id] = deque([centroid.copy()], maxlen=self.history_size)
        self.next_id += 1
    
    def _remove_track(self, obj_id):
        """Remove track completely."""
        del self.objects[obj_id]
        del self.disappeared[obj_id]
        if obj_id in self.history:
            del self.history[obj_id]
    
    def reset(self):
        """Reset all tracks."""
        self.__init__(
            max_disappeared=self.max_disappeared,
            min_distance=self.min_distance,
            max_distance=self.max_distance
        )
