from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from enum import Enum


class DeviationType(str, Enum):
    """Types of deviations."""
    STEP_SKIPPED = "step_skipped"
    STEP_ALTERED = "step_altered"
    STEP_NOT_VISIBLE = "step_not_visible"
    UNEXPECTED_ACTION = "unexpected_action"
    NO_DEVIATION = "no_deviation"


class Deviation(BaseModel):
    """Model for a deviation."""
    step_number: int
    step_description: str
    deviation_type: DeviationType
    severity: str  # low, medium, high, critical
    details: str
    timestamp: Optional[float] = None
    evidence: Optional[str] = None


class DeviationReport(BaseModel):
    """Model for deviation report."""
    total_steps: int
    steps_verified: int
    deviations_found: int
    deviations: List[Deviation]
    summary: str
    overall_status: str  # passed, failed, warning


class DeviationDetectorTool:
    """Tool for detecting deviations between plan and execution."""
    
    def __init__(self):
        """Initialize deviation detector tool."""
        pass
    
    def compare_steps(
        self,
        planned_steps: List[Dict[str, Any]],
        video_observations: List[Dict[str, Any]],
        execution_trace: List[Dict[str, Any]]
    ) -> DeviationReport:
        """
        Compare planned steps with video observations and execution trace.
        
        Args:
            planned_steps: List of planned test steps
            video_observations: List of observations from video analysis
            execution_trace: Execution trace from logs
        
        Returns:
            Deviation report
        """
        deviations = []
        steps_verified = 0
        
        # Create mapping of video observations by timestamp
        obs_by_time = {obs.get("timestamp", 0): obs for obs in video_observations}
        
        # Compare each planned step
        for step in planned_steps:
            step_num = step.get("step_number", 0)
            description = step.get("description", "")
            action_type = step.get("action_type", "")
            
            # Check if step was executed according to trace
            executed = self._check_step_execution(step, execution_trace)
            
            # Check if step is visible in video
            visible = self._check_step_visibility(step, video_observations)
            
            if not executed:
                deviations.append(Deviation(
                    step_number=step_num,
                    step_description=description,
                    deviation_type=DeviationType.STEP_SKIPPED,
                    severity="high",
                    details=f"Step was not executed according to execution trace",
                    evidence="Execution trace analysis"
                ))
            elif not visible:
                deviations.append(Deviation(
                    step_number=step_num,
                    step_description=description,
                    deviation_type=DeviationType.STEP_NOT_VISIBLE,
                    severity="medium",
                    details=f"Step was logged as executed but not visible in video",
                    evidence="Video analysis"
                ))
            else:
                steps_verified += 1
        
        # Generate summary
        total_steps = len(planned_steps)
        deviations_found = len(deviations)
        
        if deviations_found == 0:
            summary = "✅ No deviations detected. All planned steps were executed and visible in video."
            overall_status = "passed"
        elif deviations_found <= total_steps * 0.2:  # Less than 20% deviations
            summary = f"⚠️  {deviations_found} deviation(s) detected out of {total_steps} steps."
            overall_status = "warning"
        else:
            summary = f"❌ {deviations_found} deviation(s) detected out of {total_steps} steps."
            overall_status = "failed"
        
        return DeviationReport(
            total_steps=total_steps,
            steps_verified=steps_verified,
            deviations_found=deviations_found,
            deviations=deviations,
            summary=summary,
            overall_status=overall_status
        )
    
    def _check_step_execution(
        self,
        step: Dict[str, Any],
        execution_trace: List[Dict[str, Any]]
    ) -> bool:
        """
        Check if step was executed according to trace.
        
        Args:
            step: Planned step
            execution_trace: Execution trace
        
        Returns:
            True if step was executed
        """
        step_desc = step.get("description", "").lower()
        
        # Look for evidence of execution in trace
        for trace_entry in execution_trace:
            prev_step = trace_entry.get("previous_step", "").lower()
            status = trace_entry.get("status", "").lower()
            
            # Check if this trace entry relates to our step
            if any(word in prev_step for word in step_desc.split()[:3]):
                if "completed" in status or "success" in status:
                    return True
        
        return False
    
    def _check_step_visibility(
        self,
        step: Dict[str, Any],
        video_observations: List[Dict[str, Any]]
    ) -> bool:
        """
        Check if step is visible in video observations.
        
        Args:
            step: Planned step
            video_observations: Video observations
        
        Returns:
            True if step is visible
        """
        action_type = step.get("action_type", "")
        target = step.get("target", "")
        
        # Look for matching observations
        for obs in video_observations:
            obs_action = obs.get("action", "").lower()
            obs_target = obs.get("target", "").lower()
            
            # Match action type
            if action_type in obs_action:
                # If we have a target, check if it matches
                if target:
                    if target.lower() in obs_target:
                        return True
                else:
                    return True
        
        return False
    
    def create_detailed_report(
        self,
        deviation_report: DeviationReport,
        include_passed: bool = True
    ) -> str:
        """
        Create detailed markdown report.
        
        Args:
            deviation_report: Deviation report
            include_passed: Whether to include passed steps
        
        Returns:
            Markdown formatted report
        """
        lines = []
        lines.append("# Deviation Report\n")
        lines.append(f"**Summary:** {deviation_report.summary}\n")
        lines.append(f"**Overall Status:** {deviation_report.overall_status.upper()}\n")
        lines.append(f"**Total Steps:** {deviation_report.total_steps}")
        lines.append(f"**Steps Verified:** {deviation_report.steps_verified}")
        lines.append(f"**Deviations Found:** {deviation_report.deviations_found}\n")
        
        if deviation_report.deviations:
            lines.append("## Deviations\n")
            lines.append("| Step | Description | Result | Notes |")
            lines.append("|------|-------------|--------|-------|")
            
            for dev in deviation_report.deviations:
                icon = "❌" if dev.deviation_type != DeviationType.NO_DEVIATION else "✅"
                lines.append(
                    f"| {dev.step_number} | {dev.step_description[:50]}... | "
                    f"{icon} {dev.deviation_type.value} | {dev.details} |"
                )
        
        return "\n".join(lines)
