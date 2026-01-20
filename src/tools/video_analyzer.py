import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from pydantic import BaseModel
from PIL import Image
import hashlib


class VideoFrame(BaseModel):
    """Model for a video frame."""
    frame_number: int
    timestamp: float
    frame_path: Optional[Path] = None
    description: Optional[str] = None
    is_key_frame: bool = False


class VideoAnalysis(BaseModel):
    """Model for video analysis results."""
    video_path: Path
    duration: float
    fps: float
    total_frames: int
    extracted_frames: List[VideoFrame]
    key_frames: List[VideoFrame]


class VideoAnalyzerTool:
    """Tool for analyzing video recordings."""
    
    def __init__(self, output_dir: Path, fps: int = 1, max_frames: int = 300):
        """
        Initialize video analyzer tool.
        
        Args:
            output_dir: Directory to save extracted frames
            fps: Frames per second to extract
            max_frames: Maximum number of frames to extract
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.fps = fps
        self.max_frames = max_frames
    
    def extract_frames(self, video_path: Path) -> VideoAnalysis:
        """
        Extract frames from video.
        
        Args:
            video_path: Path to video file
        
        Returns:
            Video analysis with extracted frames
        """
        # Open video
        cap = cv2.VideoCapture(str(video_path))
        
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
        
        # Get video properties
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / video_fps if video_fps > 0 else 0
        
        # Calculate frame interval
        frame_interval = max(1, int(video_fps / self.fps))
        
        extracted_frames = []
        frame_number = 0
        
        # Create output directory for this video
        video_name = video_path.stem
        frames_dir = self.output_dir / f"{video_name}_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        
        while cap.isOpened() and len(extracted_frames) < self.max_frames:
            ret, frame = cap.read()
            
            if not ret:
                break
            
            # Extract frame at interval
            if frame_number % frame_interval == 0:
                timestamp = frame_number / video_fps
                
                # Save frame
                frame_path = frames_dir / f"frame_{frame_number:06d}.jpg"
                cv2.imwrite(str(frame_path), frame)
                
                extracted_frames.append(VideoFrame(
                    frame_number=frame_number,
                    timestamp=timestamp,
                    frame_path=frame_path,
                    is_key_frame=False
                ))
            
            frame_number += 1
        
        cap.release()
        
        # Detect key frames
        key_frames = self._detect_key_frames(extracted_frames)
        
        return VideoAnalysis(
            video_path=video_path,
            duration=duration,
            fps=video_fps,
            total_frames=total_frames,
            extracted_frames=extracted_frames,
            key_frames=key_frames
        )
    
    def _detect_key_frames(
        self,
        frames: List[VideoFrame],
        similarity_threshold: float = 0.85
    ) -> List[VideoFrame]:
        """
        Detect key frames (frames with significant changes).
        
        Args:
            frames: List of extracted frames
            similarity_threshold: Threshold for frame similarity (0-1)
        
        Returns:
            List of key frames
        """
        if not frames:
            return []
        
        key_frames = [frames[0]]  # First frame is always a key frame
        key_frames[0].is_key_frame = True
        
        prev_frame = None
        
        for frame in frames:
            if frame.frame_path is None:
                continue
            
            # Load current frame
            curr_img = cv2.imread(str(frame.frame_path))
            
            if prev_frame is not None:
                # Calculate similarity
                similarity = self._calculate_frame_similarity(prev_frame, curr_img)
                
                # If frames are significantly different, mark as key frame
                if similarity < similarity_threshold:
                    frame.is_key_frame = True
                    key_frames.append(frame)
            
            prev_frame = curr_img
        
        return key_frames
    
    def _calculate_frame_similarity(
        self,
        frame1: np.ndarray,
        frame2: np.ndarray
    ) -> float:
        """
        Calculate similarity between two frames using histogram comparison.
        
        Args:
            frame1: First frame
            frame2: Second frame
        
        Returns:
            Similarity score (0-1, where 1 is identical)
        """
        # Resize frames to same size if needed
        if frame1.shape != frame2.shape:
            frame2 = cv2.resize(frame2, (frame1.shape[1], frame1.shape[0]))
        
        # Convert to grayscale
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Calculate histograms
        hist1 = cv2.calcHist([gray1], [0], None, [256], [0, 256])
        hist2 = cv2.calcHist([gray2], [0], None, [256], [0, 256])
        
        # Normalize histograms
        hist1 = cv2.normalize(hist1, hist1).flatten()
        hist2 = cv2.normalize(hist2, hist2).flatten()
        
        # Calculate correlation
        similarity = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
        
        return similarity
    
    def get_frame_at_timestamp(
        self,
        video_analysis: VideoAnalysis,
        timestamp: float
    ) -> Optional[VideoFrame]:
        """
        Get frame closest to specified timestamp.
        
        Args:
            video_analysis: Video analysis results
            timestamp: Target timestamp in seconds
        
        Returns:
            Closest frame or None
        """
        if not video_analysis.extracted_frames:
            return None
        
        # Find closest frame
        closest_frame = min(
            video_analysis.extracted_frames,
            key=lambda f: abs(f.timestamp - timestamp)
        )
        
        return closest_frame
    
    def create_video_summary(
        self,
        video_analysis: VideoAnalysis,
        num_frames: int = 10
    ) -> List[VideoFrame]:
        """
        Create a summary of video with evenly distributed frames.
        
        Args:
            video_analysis: Video analysis results
            num_frames: Number of frames to include in summary
        
        Returns:
            List of summary frames
        """
        frames = video_analysis.extracted_frames
        
        if len(frames) <= num_frames:
            return frames
        
        # Select evenly distributed frames
        step = len(frames) / num_frames
        summary_frames = []
        
        for i in range(num_frames):
            idx = int(i * step)
            if idx < len(frames):
                summary_frames.append(frames[idx])
        
        return summary_frames
    
    def get_video_metadata(self, video_path: Path) -> Dict[str, Any]:
        """
        Get video metadata without extracting frames.
        
        Args:
            video_path: Path to video file
        
        Returns:
            Video metadata dictionary
        """
        cap = cv2.VideoCapture(str(video_path))
        
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0
        
        cap.release()
        
        return {
            "fps": fps,
            "total_frames": total_frames,
            "width": width,
            "height": height,
            "duration": duration,
            "duration_formatted": f"{int(duration // 60)}:{int(duration % 60):02d}"
        }
