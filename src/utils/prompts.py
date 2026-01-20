import json
from typing import List, Dict, Any

def create_report_generation_prompt(
    planning_data: Dict[str, Any],
    deviation_data: Dict[str, Any],
    test_output: Dict[str, Any] = None
) -> str:
    """
    Create prompt for generating final deviation report.
    
    Args:
        planning_data: Planning analysis data
        deviation_data: Deviation analysis data
        test_output: Test output data (optional)
    
    Returns:
        Formatted prompt string
    """
    prompt = f"""
Generate a comprehensive deviation report that compares PLANNED steps with TEST OUTPUT vs OBSERVED execution in the video.

**Planning Analysis:**
These are the planned steps for the testing created by the AI agent.
{planning_data["planning_log"]["plan"]}

**Deviation Analysis:**
These are the deviations found in the video analysis.
{json.dumps(deviation_data["deviations"], indent=2, default=str)}
Steps Verified:
{json.dumps(deviation_data["steps_verified"], indent=2, default=str)}
Verified Steps:
{json.dumps(deviation_data["verified_steps_list"], indent=2, default=str)}

**Test Output (What TestZeus Agent Reported):**
These are the test outputs reported by the TestZeus agent.
{json.dumps(test_output, indent=2, default=str) if test_output else "Not available"}

**YOUR TASK:**

1. Compare the planned steps with the test outputs and the observed execution in the video.
2. If deviations is already reported by the TestZeus agent, then that is not a deviation.
3. Generate a detailed markdown report with this EXACT structure:

# Test Execution Deviation Report

## Executive Summary
- **Test Status**: [PASSED/FAILED/WARNING based on deviations]
- **Total Steps**: [X]
- **Steps Observed**: [X]
- **Deviations Found**: [X]
- **Coverage**: [X%]

## Step-by-Step Analysis

Produce a deviation report that, for each planned step, indicates:

| Step # | Step Description | Result | Notes |
|--------|------------------|--------|-------|
| 1 | Click "Login" | ✅ Observed | - |
| 2 | Enter Password | ❌ Deviation | Step skipped in video from 00:21 |
| 3 | Submit Form | ✅ Observed | - |

**Result Column:**
- ✅ **Observed** = Step successfully executed and visible in video
- ❌ **Deviation** = Step missing, skipped, or incorrectly executed

**Notes Column:**
- For ✅ Observed: "-" or brief confirmation
- For ❌ Deviation: Specific details:
  - "Step skipped in video from [timestamp]"
  - "Not visible in frames [X-Y]"
  - "Expected [X] but observed [Y]"

## Final Verdict
[If no deviations]: ✅ **"No deviations detected."**
[If deviations found]: ❌ **"[X] deviation(s) detected - review required."**

**CRITICAL REQUIREMENTS:**
1. Include ALL planned steps in the table
2. Mark each as ✅ Observed or ❌ Deviation
3. Use specific timestamps and evidence
4. Be detailed in Notes for deviations
"""
    return prompt


def create_log_analysis_prompt(plan: str, final_response: str, is_passed: bool) -> str:
    """
    Create prompt for analyzing planning log.
    
    Args:
        plan: Test plan text
        final_response: Final response from agent
        is_passed: Whether test passed
    
    Returns:
        Formatted prompt string
    """
    return f"""
Analyze the following test execution plan and provide a structured summary:

**Test Plan:**
{plan}

**Final Result:** {final_response}
**Test Passed:** {is_passed}

Please provide:
1. A summary of the test objective
2. List of key steps (action type, target, expected outcome)
3. Any assertions or validations
4. Overall test outcome

Format your response as JSON.
"""


def create_video_frame_analysis_prompt() -> str:
    """
    Create prompt for analyzing individual video frames.
    
    Returns:
        Formatted prompt string
    """
    return """
Analyze this video frame from a test execution and describe:
1. What UI elements are visible
2. What action appears to be happening (if any)
3. Any text input, button clicks, or navigation
4. The current state of the application

Be specific and concise.
"""


def create_step_correlation_prompt(
    planned_steps: List[Dict[str, Any]],
    frame_analyses: List[Dict[str, Any]]
) -> str:
    """
    Create prompt for correlating frame analyses with planned steps.
    
    Args:
        planned_steps: List of planned steps
        frame_analyses: List of frame analysis results
    
    Returns:
        Formatted prompt string
    """
    import json
    
    return f"""
Based on the video frame analyses below, identify which planned test steps are visible:

**Planned Steps:**
{json.dumps([{
    'step': s.get('step_number'),
    'description': s.get('description'),
    'action_type': s.get('action_type')
} for s in planned_steps], indent=2)}

**Frame Analyses:**
{json.dumps(frame_analyses, indent=2)}

For each planned step, indicate:
- Whether it's visible in the video
- Which frame(s) show evidence of the step
- Any deviations or concerns

Format as JSON with structure:
{{
  "step_observations": [
    {{
      "step_number": 1,
      "visible": true/false,
      "evidence_frames": [frame_numbers],
      "timestamp": seconds,
      "notes": "description"
    }}
  ]
}}
"""


# System messages for AutoGen agents
SYSTEM_MESSAGE_LOG_PARSER = """You are a log parser agent specialized in analyzing test execution logs.
Your role is to extract and structure information from planning logs and test outputs.
Focus on identifying test steps, execution flow, and test outcomes.
Always provide structured, accurate information."""

SYSTEM_MESSAGE_VIDEO_ANALYZER = """You are a video analysis agent specialized in analyzing test execution videos.
Your role is to identify actions, UI states, and test steps visible in video frames.
Focus on matching observed actions with planned test steps.
Be precise and evidence-based in your analysis."""

SYSTEM_MESSAGE_DEVIATION_DETECTOR = """You are a deviation detection agent specialized in finding discrepancies.
Your role is to compare planned test steps with actual execution evidence.
Identify and classify deviations: skipped steps, altered steps, or steps not visible in video.
Provide clear severity levels and detailed explanations."""

SYSTEM_MESSAGE_REPORT_GENERATOR = """You are a report generation agent specialized in creating comprehensive test reports.
Your role is to synthesize analysis data into clear, actionable deviation reports.
Create well-structured markdown reports with executive summaries, detailed findings, and recommendations.
Use professional language and clear formatting."""
