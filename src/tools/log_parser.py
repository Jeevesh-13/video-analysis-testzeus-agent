import json
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional
from pathlib import Path
from pydantic import BaseModel


class TestStep(BaseModel):
    """Model for a test step."""
    step_number: int
    description: str
    action_type: str  # navigate, click, input, validate, assert
    target: Optional[str] = None
    expected_outcome: Optional[str] = None


class PlanningLog(BaseModel):
    """Model for planning log."""
    plan: str
    steps: List[TestStep]
    final_response: str
    is_passed: bool
    raw_data: Dict[str, Any]


class TestOutput(BaseModel):
    """Model for test output."""
    test_name: str
    status: str  # passed, failed, skipped
    failure_message: Optional[str] = None
    expected_result: Optional[str] = None
    actual_result: Optional[str] = None
    properties: Dict[str, str]


class LogParserTool:
    """Tool for parsing planning logs and test outputs."""
    
    def __init__(self):
        """Initialize log parser tool."""
        pass
    
    def parse_planning_log(self, log_path: Path) -> PlanningLog:
        """
        Parse agent planning log JSON file.
        
        Args:
            log_path: Path to agent_inner_logs.json
        
        Returns:
            Parsed planning log
        """
        with open(log_path, 'r') as f:
            data = json.load(f)
        
        # Extract planner agent messages
        planner_messages = data.get("planner_agent", [])
        
        # Find the final plan
        plan_text = ""
        final_response = ""
        is_passed = False
        
        for msg in planner_messages:
            if msg.get("role") == "assistant":
                content = msg.get("content", {})
                if isinstance(content, dict):
                    if "plan" in content:
                        plan_text = content["plan"]
                    if "final_response" in content:
                        final_response = content["final_response"]
                    if "is_passed" in content:
                        is_passed = content["is_passed"]
        
        # Parse steps from plan
        steps = self._parse_steps_from_plan(plan_text)
        
        return PlanningLog(
            plan=plan_text,
            steps=steps,
            final_response=final_response,
            is_passed=is_passed,
            raw_data=data
        )
    
    def _parse_steps_from_plan(self, plan_text: str) -> List[TestStep]:
        """
        Parse individual steps from plan text.
        
        Args:
            plan_text: Plan text with numbered steps
        
        Returns:
            List of parsed test steps
        """
        steps = []
        lines = plan_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line starts with a number
            if line[0].isdigit():
                # Extract step number and description
                parts = line.split('.', 1)
                if len(parts) == 2:
                    step_num = int(parts[0].strip())
                    description = parts[1].strip()
                    
                    # Determine action type
                    action_type = self._determine_action_type(description)
                    
                    # Extract target if possible
                    target = self._extract_target(description)
                    
                    steps.append(TestStep(
                        step_number=step_num,
                        description=description,
                        action_type=action_type,
                        target=target
                    ))
        
        return steps
    
    def _determine_action_type(self, description: str) -> str:
        """Determine action type from description."""
        description_lower = description.lower()
        
        if "navigate" in description_lower or "go to" in description_lower:
            return "navigate"
        elif "click" in description_lower or "select" in description_lower:
            return "click"
        elif "enter" in description_lower or "type" in description_lower or "input" in description_lower:
            return "input"
        elif "validate" in description_lower or "verify" in description_lower or "check" in description_lower:
            return "validate"
        elif "assert" in description_lower or "confirm" in description_lower:
            return "assert"
        else:
            return "other"
    
    def _extract_target(self, description: str) -> Optional[str]:
        """Extract target element from description."""
        # Simple extraction - look for quoted text
        import re
        matches = re.findall(r"'([^']*)'|\"([^\"]*)\"", description)
        if matches:
            return matches[0][0] or matches[0][1]
        return None
    
    def parse_test_output(self, output_path: Path) -> TestOutput:
        """
        Parse test output XML file.
        
        Args:
            output_path: Path to test_result.xml
        
        Returns:
            Parsed test output
        """
        tree = ET.parse(output_path)
        root = tree.getroot()
        
        # Find testcase element
        testcase = root.find(".//testcase")
        if testcase is None:
            raise ValueError("No testcase found in XML")
        
        test_name = testcase.get("name", "Unknown")
        
        # Check for failure
        failure = testcase.find("failure")
        if failure is not None:
            status = "failed"
            failure_message = failure.get("message", "")
            
            # Parse expected vs actual from failure message
            expected_result = None
            actual_result = None
            
            if "EXPECTED RESULT:" in failure_message and "ACTUAL RESULT:" in failure_message:
                parts = failure_message.split("ACTUAL RESULT:")
                expected_part = parts[0].replace("EXPECTED RESULT:", "").strip()
                actual_part = parts[1].strip() if len(parts) > 1 else ""
                
                expected_result = expected_part
                actual_result = actual_part
        else:
            status = "passed"
            failure_message = None
            expected_result = None
            actual_result = None
        
        # Extract properties
        properties = {}
        props_elem = testcase.find("properties")
        if props_elem is not None:
            for prop in props_elem.findall("property"):
                name = prop.get("name", "")
                value = prop.get("value", "")
                properties[name] = value
        
        return TestOutput(
            test_name=test_name,
            status=status,
            failure_message=failure_message,
            expected_result=expected_result,
            actual_result=actual_result,
            properties=properties
        )
    
    def get_execution_trace(self, log_path: Path) -> List[Dict[str, Any]]:
        """
        Extract execution trace from planning log.
        
        Args:
            log_path: Path to agent_inner_logs.json
        
        Returns:
            List of execution steps with status
        """
        with open(log_path, 'r') as f:
            data = json.load(f)
        
        planner_messages = data.get("planner_agent", [])
        
        execution_trace = []
        
        for i, msg in enumerate(planner_messages):
            if msg.get("role") == "user" and "previous_step" in msg.get("content", ""):
                content = msg.get("content", "")
                
                # Parse execution details
                step_info = {
                    "step_index": i,
                    "previous_step": self._extract_field(content, "previous_step"),
                    "status": self._extract_field(content, "Verification_Status"),
                    "verification": self._extract_field(content, "Verification_Details"),
                }
                
                execution_trace.append(step_info)
        
        return execution_trace
    
    def _extract_field(self, content: str, field_name: str) -> str:
        """Extract field value from content string."""
        lines = content.split('\n')
        for line in lines:
            if line.startswith(f"{field_name}:"):
                return line.replace(f"{field_name}:", "").strip()
        return ""
