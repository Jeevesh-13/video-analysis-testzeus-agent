import argparse
import sys
from pathlib import Path

from src.orchestrator import VideoAnalysisOrchestrator
from src.utils.logger import setup_logger
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn


console = Console()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Video Analysis Agent for Hercules Test Runs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze using default input/output directories from config
  python -m src.cli
  
  # Analyze with custom input directory
  python -m src.cli --input-dir ./my_test_data
  
  # Analyze specific files
  python -m src.cli --video video.webm --planning-log logs.json --test-output result.xml
  
  # Use custom config file
  python -m src.cli --config ./my_config.yaml
        """
    )
    
    parser.add_argument(
        "--input-dir",
        type=Path,
        help="Input directory containing test artifacts (default: from config)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Output directory for reports (default: from config)"
    )
    
    parser.add_argument(
        "--video",
        type=Path,
        help="Path to video file (for single file analysis)"
    )
    
    parser.add_argument(
        "--planning-log",
        type=Path,
        help="Path to planning log JSON file (for single file analysis)"
    )
    
    parser.add_argument(
        "--test-output",
        type=Path,
        help="Path to test output XML file (optional, for single file analysis)"
    )
    
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to custom config.yaml file"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    
    args = parser.parse_args()
    
    # Print banner
    console.print(Panel.fit(
        "[bold cyan]🎥 Video Analysis Agent[/bold cyan]\n"
        "[dim]Analyzing Hercules Test Runs[/dim]",
        border_style="cyan"
    ))
    
    try:
        # Initialize orchestrator
        orchestrator = VideoAnalysisOrchestrator(
            config_path=str(args.config) if args.config else None
        )
        
        # Run analysis
        if args.video and args.planning_log:
            # Single file analysis
            console.print("\n[bold]Running single file analysis...[/bold]\n")
            
            results = orchestrator.analyze_single_video(
                video_path=args.video,
                planning_log_path=args.planning_log,
                test_output_path=args.test_output,
                output_dir=args.output_dir
            )
        else:
            # Directory-based analysis
            console.print("\n[bold]Running directory-based analysis...[/bold]\n")
            
            results = orchestrator.analyze(
                input_dir=args.input_dir,
                output_dir=args.output_dir
            )
        
        # Print success message
        console.print("\n" + "="*60)
        console.print("[bold green]✅ Analysis Complete![/bold green]")
        console.print("="*60)
        console.print(f"\n📊 [bold]Report:[/bold] {results['report_path']}")
        console.print(f"📊 [bold]Data:[/bold] {results['analysis_path']}\n")
        
        # Print report preview
        console.print(Panel(
            results['report'][:500] + "\n\n[dim]... (see full report in output file)[/dim]",
            title="[bold]Report Preview[/bold]",
            border_style="green"
        ))
        
        return 0
    
    except FileNotFoundError as e:
        console.print(f"\n[bold red]❌ Error:[/bold red] {e}\n", style="red")
        return 1
    
    except Exception as e:
        console.print(f"\n[bold red]❌ Unexpected error:[/bold red] {e}\n", style="red")
        import traceback
        console.print("[dim]" + traceback.format_exc() + "[/dim]")
        return 1


if __name__ == "__main__":
    sys.exit(main())
