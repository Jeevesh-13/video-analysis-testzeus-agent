from typing import Dict, Any, List, Optional
from pathlib import Path
import json

from src.config_loader import get_config_loader
from src.tools import (
    LogParserTool,
    VideoAnalyzerTool,
    DeviationDetectorTool
)
from src.utils.logger import get_logger
from src.agents.langchain_orchestrator import LangChainAgentOrchestrator
from src.utils.comprehensive_video_analysis import analyze_video_with_all_frames


logger = get_logger()


class VideoAnalysisAgents:
    """Container for all video analysis agents using LangChain."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize video analysis agents.
        
        Args:
            config_path: Path to config file (optional)
        """
        # Load configuration
        self.config_loader = get_config_loader()
        if config_path:
            self.config_loader.config_path = Path(config_path)
        
        self.config = self.config_loader.load()
        
        # Initialize tools
        self.log_parser = LogParserTool()
        self.video_analyzer = VideoAnalyzerTool(
            output_dir=Path(self.config.paths.temp_dir),
            fps=self.config.video.frame_extraction.get("fps", 1),
            max_frames=self.config.video.frame_extraction.get("max_frames", 300)
        )
        self.deviation_detector = DeviationDetectorTool()
        
        # Initialize LangChain orchestrator (handles all LLM interactions)
        self.langchain_orchestrator = LangChainAgentOrchestrator(self.config)
        
        logger.info(f"✅ Video analysis agents initialized with {self.config.llm.provider}")

    
    def analyze_planning_log(self, log_path: Path) -> Dict[str, Any]:
        """
        Analyze planning log using structured parsing (no LLM needed).
        
        Args:
            log_path: Path to planning log
        
        Returns:
            Parsed planning data with structured information
        """
        logger.info(f"📋 Analyzing planning log: {log_path}")
        
        # Parse log using tool - this already gives us structured data
        planning_log = self.log_parser.parse_planning_log(log_path)
        execution_trace = self.log_parser.get_execution_trace(log_path)
        
        # Extract structured information directly (no LLM needed)
        structured_steps = []
        for step in planning_log.steps:
            structured_steps.append({
                "step_number": step.step_number,
                "description": step.description,
                "action_type": step.action_type,
                "target": step.target,
                "expected_outcome": step.expected_outcome
            })
        
        # Return structured data directly
        return {
            "planning_log": planning_log.model_dump(),
            "execution_trace": execution_trace,
            "structured_steps": structured_steps,
            "test_objective": planning_log.plan.split('\n')[0] if planning_log.plan else "",
            "final_result": planning_log.final_response,
            "test_passed": planning_log.is_passed
        }
    
    def analyze_and_detect_deviations(
        self,
        video_path: Path,
        planned_steps: List[Dict[str, Any]],
        execution_trace: List[Dict[str, Any]],
        expected_step_range: Optional[tuple[int, int]] = None,
        video_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze video using ALL frames (comprehensive analysis).
        
        Args:
            video_path: Path to video file
            planned_steps: List of planned steps
            execution_trace: Execution trace from logs
            expected_step_range: Optional (start, end) for multi-video
            video_context: Optional context string
        
        Returns:
            Deviation report with findings
        """
        
        return analyze_video_with_all_frames(
            video_analyzer=self.video_analyzer,
            langchain_orchestrator=self.langchain_orchestrator,
            video_path=video_path,
            planned_steps=planned_steps,
            execution_trace=execution_trace,
            expected_step_range=expected_step_range,
            video_context=video_context
        )


    
    def generate_report(
        self,
        planning_data: Dict[str, Any],
        deviation_data: Dict[str, Any],
        test_output: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate final report using LangChain orchestrator.
        
        Args:
            planning_data: Planning analysis
            deviation_data: Deviation analysis with video metadata
            test_output: Test output data (optional)
        
        Returns:
            Formatted report
        """
        logger.info("📝 Generating final report...")
        
        # Use LangChain orchestrator for report generation
        report = self.langchain_orchestrator.generate_report(
            planning_data,
            deviation_data,
            test_output
        )
        
        return report
