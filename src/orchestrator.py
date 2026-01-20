from pathlib import Path
from typing import Optional, Dict, Any
import json
from datetime import datetime

from src.config_loader import get_config, get_config_loader
from src.agents import VideoAnalysisAgents
from src.tools import LogParserTool
from src.utils.logger import setup_logger, get_logger
from src.utils.comprehensive_video_analysis import analyze_multiple_videos_comprehensive


class VideoAnalysisOrchestrator:
    """Main orchestrator for video analysis workflow."""
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize orchestrator.
        
        Args:
            config_path: Path to config file (optional)
        """
        # Load configuration
        if config_path:
            config_loader = get_config_loader()
            config_loader.config_path = Path(config_path)
        
        self.config = get_config()
        
        # Setup logging
        self.logger = setup_logger(
            level=self.config.logging.level,
            log_file=self.config.logging.file,
            console_output=self.config.logging.console
        )
        
        self.logger.info("🚀 Video Analysis Agent initialized")
        
        # Initialize agents
        self.agents = VideoAnalysisAgents(config_path)
        
        # Initialize tools
        self.log_parser = LogParserTool()
    
    def analyze(
        self,
        input_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Run complete analysis workflow.
        
        Args:
            input_dir: Directory containing input files (optional, uses config default)
            output_dir: Directory for output files (optional, uses config default)
        
        Returns:
            Analysis results dictionary
        """
        # Determine paths
        if input_dir is None:
            input_dir = Path(self.config.paths.input_dir)
        else:
            input_dir = Path(input_dir)
        
        if output_dir is None:
            output_dir = Path(self.config.paths.output_dir)
        else:
            output_dir = Path(output_dir)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"📂 Input directory: {input_dir}")
        self.logger.info(f"📂 Output directory: {output_dir}")
        
        # Find input files
        planning_log_path = input_dir / self.config.paths.planning_log
        test_output_path = input_dir / self.config.paths.test_output
        
        # Find video file
        # Find ALL video files (sorted)
        video_files = sorted(list(input_dir.glob(self.config.paths.video_pattern)))
        if not video_files:
            raise FileNotFoundError(f"No video files found matching pattern: {self.config.paths.video_pattern}")
        
        self.logger.info(f"📋 Planning log: {planning_log_path}")
        self.logger.info(f"📄 Test output: {test_output_path}")
        self.logger.info(f"🎥 Found {len(video_files)} video file(s)")
        for idx, vf in enumerate(video_files):
            self.logger.info(f"   {idx+1}. {vf.name}")
        
        # Step 1: Analyze planning log
        self.logger.info("\n" + "="*60)
        self.logger.info("STEP 1: Analyzing Planning Log")
        self.logger.info("="*60)
        
        planning_data = self.agents.analyze_planning_log(planning_log_path)
        planned_steps = planning_data["planning_log"]["steps"]
        
        self.logger.info(f"✅ Found {len(planned_steps)} planned steps")
        
        # Step 2: Parse test output
        self.logger.info("\n" + "="*60)
        self.logger.info("STEP 2: Parsing Test Output")
        self.logger.info("="*60)
        
        test_output = None
        if test_output_path.exists():
            test_output_obj = self.log_parser.parse_test_output(test_output_path)
            test_output = test_output_obj.model_dump()
            self.logger.info(f"✅ Test status: {test_output['status']}")
        else:
            self.logger.warning("⚠️  Test output file not found")
        
        # Step 3: Analyze video(s) with ALL frames
        self.logger.info("\n" + "="*60)
        if len(video_files) == 1:
            self.logger.info("STEP 3: Analyzing Video with ALL Frames")
        else:
            self.logger.info(f"STEP 3: Analyzing {len(video_files)} Videos (Multi-Video Strategy)")
        self.logger.info("="*60)
        
        if len(video_files) == 1:
            # Single video - analyze with ALL frames
            self.logger.info("📹 Single video mode - using ALL frames")
            deviation_data = self.agents.analyze_and_detect_deviations(
                video_files[0],
                planning_data["structured_steps"],
                planning_data["execution_trace"]
            )
        else:
            # Multiple videos - use multi-video strategy with ALL frames
            self.logger.info(f"📹 Multi-video mode - {len(video_files)} videos")
            self.logger.info("🎯 Using multi-video strategy with ALL frames")
            
            deviation_data = analyze_multiple_videos_comprehensive(
                video_analyzer=self.agents.video_analyzer,
                langchain_orchestrator=self.agents.langchain_orchestrator,
                video_paths=video_files,
                planned_steps=planning_data["structured_steps"],
                execution_trace=planning_data["execution_trace"]
            )
        
        self.logger.info(f"✅ Analysis complete")
        self.logger.info(f"✅ Found {deviation_data.get('deviations_found', 0)} deviation(s)")

        
        # Step 4: Generate report
        self.logger.info("\n" + "="*60)
        self.logger.info("STEP 4: Generating Report")
        self.logger.info("="*60)
        
        report = self.agents.generate_report(
            planning_data,
            deviation_data,
            test_output
        )
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save report
        report_path = output_dir / f"deviation_report_{timestamp}.md"
        with open(report_path, 'w') as f:
            f.write(report)
        
        self.logger.info(f"✅ Report saved to: {report_path}")
        
        # Save raw analysis data
        analysis_data = {
            "timestamp": timestamp,
            "input_files": {
                "planning_log": str(planning_log_path),
                "test_output": str(test_output_path),
                "videos": [str(vf) for vf in video_files]  # Support multiple videos
            },
            "planning_data": planning_data,
            "deviation_data": deviation_data,
            "test_output": test_output
        }
        
        analysis_path = output_dir / f"analysis_data_{timestamp}.json"
        with open(analysis_path, 'w') as f:
            json.dump(analysis_data, f, indent=2, default=str)
        
        self.logger.info(f"✅ Analysis data saved to: {analysis_path}")
        
        # Print summary
        self.logger.info("\n" + "="*60)
        self.logger.info("ANALYSIS COMPLETE")
        self.logger.info("="*60)
        self.logger.info(f"📊 Report: {report_path}")
        self.logger.info(f"📊 Data: {analysis_path}")
        
        return {
            "report_path": str(report_path),
            "analysis_path": str(analysis_path),
            "report": report,
            "analysis_data": analysis_data
        }
    
    def analyze_single_video(
        self,
        video_path: Path,
        planning_log_path: Path,
        test_output_path: Optional[Path] = None,
        output_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Analyze a single video with specific files.
        
        Args:
            video_path: Path to video file
            planning_log_path: Path to planning log
            test_output_path: Path to test output (optional)
            output_dir: Output directory (optional)
        
        Returns:
            Analysis results
        """
        # Create temporary input directory structure
        import shutil
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_input = Path(temp_dir) / "inputs"
            temp_input.mkdir()
            
            # Copy files to temp directory
            shutil.copy(video_path, temp_input / video_path.name)
            shutil.copy(planning_log_path, temp_input / self.config.paths.planning_log)
            
            if test_output_path and test_output_path.exists():
                shutil.copy(test_output_path, temp_input / self.config.paths.test_output)
            
            # Run analysis
            return self.analyze(input_dir=temp_input, output_dir=output_dir)
