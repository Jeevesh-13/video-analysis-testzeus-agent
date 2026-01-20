from typing import Dict, Any, List, Optional
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class VideoSegment:
    """Represents a video segment covering specific test steps."""
    video_id: str
    video_path: Path
    start_step: int  # First step expected in this video
    end_step: int    # Last step expected in this video
    duration: float
    verified_steps: List[int] = field(default_factory=list)
    deviations: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class MultiVideoAnalysisContext:
    """Context for analyzing multiple videos from same test execution."""
    execution_id: str
    total_steps: int
    videos: List[VideoSegment] = field(default_factory=list)
    
    def add_video_analysis(self, video_segment: VideoSegment):
        """Add analysis results from a video segment."""
        self.videos.append(video_segment)
    
    def get_step_coverage(self, step_number: int) -> List[str]:
        """Get which videos should cover this step."""
        covering_videos = []
        for video in self.videos:
            if video.start_step <= step_number <= video.end_step:
                covering_videos.append(video.video_id)
        return covering_videos
    
    def is_step_verified(self, step_number: int) -> bool:
        """Check if step is verified in ANY video that should cover it."""
        covering_videos = self.get_step_coverage(step_number)
        
        for video in self.videos:
            if video.video_id in covering_videos:
                if step_number in video.verified_steps:
                    return True
        
        return False
    
    def get_true_deviations(self) -> List[Dict[str, Any]]:
        """
        Get deviations that are truly missing across ALL relevant videos.
        
        A deviation is only reported if:
        1. Step was expected in at least one video
        2. Step was NOT verified in ANY video that should cover it
        """
        true_deviations = []
        deviation_map = {}
        
        # Collect all deviations
        for video in self.videos:
            for dev in video.deviations:
                step_num = dev.get("step_number")
                
                # Check if this step is verified in any other video
                if not self.is_step_verified(step_num):
                    # Only keep highest severity deviation for each step
                    if step_num not in deviation_map:
                        deviation_map[step_num] = dev
                    else:
                        existing_severity = self._get_severity_level(deviation_map[step_num].get("severity"))
                        new_severity = self._get_severity_level(dev.get("severity"))
                        if new_severity > existing_severity:
                            deviation_map[step_num] = dev
        
        return list(deviation_map.values())
    
    def _get_severity_level(self, severity: str) -> int:
        """Convert severity to numeric level."""
        levels = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        return levels.get(severity, 0)
    
    def get_coverage_summary(self) -> Dict[str, Any]:
        """Get summary of step coverage across all videos."""
        all_verified = set()
        for video in self.videos:
            all_verified.update(video.verified_steps)
        
        return {
            "total_steps": self.total_steps,
            "verified_steps": len(all_verified),
            "coverage_percentage": (len(all_verified) / self.total_steps * 100) if self.total_steps > 0 else 0,
            "videos_analyzed": len(self.videos),
            "step_coverage_map": {
                step: self.get_step_coverage(step)
                for step in range(1, self.total_steps + 1)
            }
        }


def infer_video_step_range(
    video_index: int,
    total_videos: int,
    total_steps: int,
    overlap_steps: int = 2
) -> tuple[int, int]:
    """
    Infer which steps a video should cover based on its position.
    
    Args:
        video_index: 0-based index of video
        total_videos: Total number of videos
        total_steps: Total number of test steps
        overlap_steps: Number of steps to overlap between videos
    
    Returns:
        (start_step, end_step) tuple (1-indexed)
    """
    if total_videos == 1:
        return (1, total_steps)
    
    steps_per_video = total_steps // total_videos
    
    start_step = video_index * steps_per_video + 1
    
    if video_index == total_videos - 1:
        # Last video covers remaining steps
        end_step = total_steps
    else:
        end_step = start_step + steps_per_video - 1 + overlap_steps
    
    return (max(1, start_step), min(total_steps, end_step))
