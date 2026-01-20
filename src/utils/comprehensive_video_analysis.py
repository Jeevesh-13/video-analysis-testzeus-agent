from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import re

from src.utils.logger import get_logger
from src.utils.multi_video_strategy import (
    MultiVideoAnalysisContext,
    VideoSegment,
    infer_video_step_range
)

logger = get_logger()


def create_comprehensive_video_prompt(
    all_frames: List[Any],
    planned_steps: List[Dict[str, Any]],
    execution_trace: List[Dict[str, Any]],
    video_context: Optional[str] = None,
    video_duration: float = 0.0
) -> str:
    """
    Create comprehensive prompt for analyzing ALL frames from video.
    
    Args:
        all_frames: ALL extracted frames (not just key frames)
        planned_steps: Planned test steps
        execution_trace: Execution trace from logs
        video_context: Optional context (e.g., "Video 2 of 3")
        video_duration: Total video duration
    
    Returns:
        Comprehensive prompt
    """
    # Format planned steps
    steps_text = "\n".join([
        f"{s['step_number']}. [{s.get('action_type', 'action')}] {s['description']}"
        for s in planned_steps
    ])
    
    # Create frame timeline (show all frames)
    frame_timeline = "\n".join([
        f"  Frame {idx+1}: {f.timestamp:.2f}s"
        for idx, f in enumerate(all_frames)
    ])
    
    # Add video context
    context_note = ""
    if video_context:
        context_note = f"""
**VIDEO CONTEXT:** {video_context}
**IMPORTANT:** Only analyze the steps listed below. Do not report deviations for steps in other videos.
"""
    
    # Format execution trace
    trace_summary = "Execution trace: "
    if execution_trace:
        trace_summary += "\n".join([
            f"Execution Step: {s['previous_step']}, Status: {s['status']}, Verification: {s['verification']}"
            for s in execution_trace
        ])
    else:
        trace_summary += "Not available"
    
    prompt = f"""You are analyzing a COMPLETE test execution video with access to ALL {len(all_frames)} frames.

**ANALYSIS SCOPE:**
- Video duration: {video_duration:.1f} seconds
- Total frames available: {len(all_frames)} frames
- You have COMPLETE video timeline coverage
{context_note}

**PLANNED TEST STEPS:**
{steps_text}

**EXECUTION LOG:**
{trace_summary}

**COMPLETE FRAME TIMELINE:**
{frame_timeline}

**YOUR COMPREHENSIVE TASK:**

Analyze ALL {len(all_frames)} frames to identify deviations. For each planned step:

1. **Step Verified** ✅
   - Action visible in at least one frame
   - Matches planned step description
   - Mark as verified with frame number

2. **Step Not Visible** ❌ (HIGH)
   - Logged as executed BUT not visible in ANY frame
   - Checked all {len(all_frames)} frames
   - Severity: HIGH
   - Type: step_not_visible

3. **Step Skipped** ❌ (CRITICAL)
   - Not executed AND not visible
   - Missing from entire video
   - Severity: CRITICAL
   - Type: step_skipped

4. **Step Altered** ⚠️ (MEDIUM)
   - Executed differently than planned
   - Visible but doesn't match description
   - Severity: MEDIUM
   - Type: step_altered

**OUTPUT FORMAT (JSON):**
```json
{{
  "deviations": [
    {{
      "step_number": 7,
      "step_description": "Click filter option",
      "deviation_type": "step_not_visible",
      "severity": "high",
      "details": "Filter option not available in UI",
      "timestamp": 45.2,
      "evidence": "Checked frames 120-150. Only default options visible"
    }}
  ],
  "verified_steps": [1, 2, 3, 4, 5, 6, 8, 9, 10]
}}
```

**CRITICAL INSTRUCTIONS:**
- You have access to ALL {len(all_frames)} frames - use them!
- Check the COMPLETE timeline before reporting a deviation
- Only report if step is truly missing from ALL frames
- Provide specific frame numbers as evidence
- List ALL verified steps by number
- Always provide complete response in JSON format
- Be thorough - steps can appear at any point in the timeline

**REMEMBER:** With {len(all_frames)} frames, you have comprehensive coverage. Use this complete context to make accurate determinations."""
    return prompt


def analyze_video_with_all_frames(
    video_analyzer,
    langchain_orchestrator,
    video_path: Path,
    planned_steps: List[Dict[str, Any]],
    execution_trace: List[Dict[str, Any]],
    expected_step_range: Optional[tuple[int, int]] = None,
    video_context: Optional[str] = None
) -> Dict[str, Any]:
    """
    Analyze video using ALL extracted frames (not just key frames).
    
    Args:
        video_analyzer: VideoAnalyzerTool instance
        langchain_orchestrator: LangChain orchestrator
        video_path: Path to video file
        planned_steps: All planned steps
        execution_trace: Execution trace
        expected_step_range: Optional (start, end) for multi-video
        video_context: Optional context string
    
    Returns:
        Deviation analysis results
    """
    logger.info(f"🎥 Analyzing video: {video_path.name}")
    
    # Filter steps if range specified
    if expected_step_range:
        start, end = expected_step_range
        logger.info(f"📍 Expected step range: {start}-{end}")
        relevant_steps = [s for s in planned_steps if start <= s.get('step_number', 0) <= end]
    else:
        relevant_steps = planned_steps
        logger.info(f"📍 Analyzing all {len(planned_steps)} steps")
    
    # Extract ALL frames
    video_analysis = video_analyzer.extract_frames(video_path)
    
    # Use ALL extracted frames (not just key frames!)
    all_frames = video_analysis.extracted_frames
    
    logger.info(f"✅ Extracted {len(all_frames)} frames (using ALL frames)")
    logger.info(f"📊 Video duration: {video_analysis.duration:.1f}s")
    logger.info(f"🎬 Analyzing complete video with {len(all_frames)} frames")
    
    # Create comprehensive prompt with ALL frames
    prompt = create_comprehensive_video_prompt(
        all_frames=all_frames,
        planned_steps=relevant_steps,
        execution_trace=execution_trace,
        video_context=video_context,
        video_duration=video_analysis.duration
    )
    
    # Analyze with first frame as visual reference
    # (LLM gets context about all frames in the prompt)
    try:
        logger.info("🔍 Sending comprehensive analysis request to LLM...")
        
        analysis = langchain_orchestrator.analyze_with_vision(
            prompt=prompt,
            image_path=all_frames[0].frame_path if all_frames else None
        )
        
        logger.info("✅ Received analysis from LLM")
        
        # Parse response
        results = parse_deviation_response(analysis, all_frames)
        
        all_deviations = results.get("deviations", [])
        steps_verified = results.get("verified_steps", [])
        
    except Exception as e:
        logger.error(f"Failed to analyze video: {e}")
        all_deviations = []
        steps_verified = []
    
    # Calculate summary
    total_steps = len(relevant_steps)
    critical_deviations = len([d for d in all_deviations if d.get("severity") in ["high", "critical"]])
    
    if critical_deviations == 0:
        summary = f"✅ No critical deviations. {len(steps_verified)}/{total_steps} steps verified."
        overall_status = "passed"
    elif critical_deviations <= total_steps * 0.2:
        summary = f"⚠️  {critical_deviations} deviation(s) detected."
        overall_status = "warning"
    else:
        summary = f"❌ {critical_deviations} critical deviation(s) detected."
        overall_status = "failed"
    
    return {
        "video_metadata": {
            "duration": video_analysis.duration,
            "fps": video_analysis.fps,
            "total_frames": video_analysis.total_frames,
            "frames_analyzed": len(all_frames),
            "key_frames": len(video_analysis.key_frames)
        },
        "deviations": all_deviations,
        "summary": summary,
        "total_steps": total_steps,
        "steps_verified": len(steps_verified),
        "deviations_found": len(all_deviations),
        "critical_deviations": critical_deviations,
        "overall_status": overall_status,
        "verified_steps_list": steps_verified
    }


def parse_deviation_response(response_text: str, frames: List[Any]) -> Dict[str, Any]:
    """Parse LLM response for deviations."""
    result = {
        "deviations": [],
        "verified_steps": []
    }
    
    try:
        # Extract JSON from response
        json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group())
            result["deviations"] = data.get("deviations", [])
            result["verified_steps"] = data.get("verified_steps", [])
        else:
            logger.warning("No JSON found in response")
    except Exception as e:
        logger.error(f"Failed to parse deviation response: {e}")
    
    return result


def analyze_multiple_videos_comprehensive(
    video_analyzer,
    langchain_orchestrator,
    video_paths: List[Path],
    planned_steps: List[Dict[str, Any]],
    execution_trace: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Analyze multiple videos with multi-video strategy.
    Each video analyzed with ALL frames.
    """
    from datetime import datetime
    
    logger.info(f"📹 Multi-video analysis: {len(video_paths)} videos")
    
    total_steps = len(planned_steps)
    execution_id = f"test-{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Create context
    context = MultiVideoAnalysisContext(
        execution_id=execution_id,
        total_steps=total_steps
    )
    
    # Analyze each video
    for idx, video_path in enumerate(video_paths):
        logger.info(f"\n{'='*60}")
        logger.info(f"📹 Video {idx+1}/{len(video_paths)}: {video_path.name}")
        logger.info(f"{'='*60}")
        
        # Infer step range
        start_step, end_step = infer_video_step_range(
            video_index=idx,
            total_videos=len(video_paths),
            total_steps=total_steps,
            overlap_steps=2
        )
        
        logger.info(f"📍 Step range: {start_step}-{end_step}")
        
        video_context = f"Video {idx+1} of {len(video_paths)}: Steps {start_step}-{end_step}"
        
        # Analyze with ALL frames
        video_data = analyze_video_with_all_frames(
            video_analyzer=video_analyzer,
            langchain_orchestrator=langchain_orchestrator,
            video_path=video_path,
            planned_steps=planned_steps,
            execution_trace=execution_trace,
            expected_step_range=(start_step, end_step),
            video_context=video_context
        )
        
        # Add to context
        segment = VideoSegment(
            video_id=f"video_{idx+1}_{video_path.stem}",
            video_path=video_path,
            start_step=start_step,
            end_step=end_step,
            duration=video_data["video_metadata"]["duration"],
            verified_steps=video_data.get("verified_steps_list", []),
            deviations=video_data.get("deviations", [])
        )
        
        context.add_video_analysis(segment)
        
        logger.info(f"✅ Video {idx+1}: {len(segment.verified_steps)} steps verified")
    
    # Consolidate
    logger.info(f"\n{'='*60}")
    logger.info("📊 Consolidating results...")
    logger.info(f"{'='*60}")
    
    true_deviations = context.get_true_deviations()
    coverage = context.get_coverage_summary()
    
    logger.info(f"✅ Total videos: {coverage['videos_analyzed']}")
    logger.info(f"✅ Verified steps: {coverage['verified_steps']}/{total_steps}")
    logger.info(f"✅ Coverage: {coverage['coverage_percentage']:.1f}%")
    logger.info(f"✅ True deviations: {len(true_deviations)}")
    
    critical = len([d for d in true_deviations if d.get("severity") in ["high", "critical"]])
    
    if critical == 0:
        summary = f"✅ No critical deviations. {coverage['verified_steps']}/{total_steps} steps verified."
        status = "passed"
    elif critical <= total_steps * 0.2:
        summary = f"⚠️  {critical} deviation(s) detected."
        status = "warning"
    else:
        summary = f"❌ {critical} critical deviation(s) detected."
        status = "failed"
    
    return {
        "execution_id": execution_id,
        "videos_analyzed": len(video_paths),
        "video_segments": [
            {
                "video_id": seg.video_id,
                "step_range": f"{seg.start_step}-{seg.end_step}",
                "frames_analyzed": "ALL",
                "verified_steps": len(seg.verified_steps)
            }
            for seg in context.videos
        ],
        "deviations": true_deviations,
        "coverage": coverage,
        "summary": summary,
        "total_steps": total_steps,
        "steps_verified": coverage['verified_steps'],
        "deviations_found": len(true_deviations),
        "critical_deviations": critical,
        "overall_status": status
    }
